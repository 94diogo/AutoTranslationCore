// Teste da API v1 do Auto Translation Core.
//
// Uso (6 argumentos): test_core <par A> <entrada A.txt> <saida esperada A.txt> <par B> <par C> <par D>
//  - A é o par do golden set (ex.: en-pt do MCM); B, C e D são outros pares.
//  - Saída: 0 se tudo passou e nada foi pulado; 1 se algo falhou; 3 se só houve pulados; 2 se o uso está errado.
//
// Cobre: handles novos por GetModel e variantes do caminho (barra final, maiúsculas, \.\, barras normais,
// caminho longo) no mesmo modelo; soltar um handle duas vezes não tira a referência de outro handle do mesmo
// par; handle solto não traduz mesmo com o par no cache; par com handle não sai; excedente sai quando o handle
// é solto; soltar o handle durante uma tradução não tira o par do cache (inUse); LRU pela ordem de liberação;
// falhas (pasta inexistente, sem modelo, model.bin corrompido) não expulsam ninguém do cache cheio; carga
// concorrente do mesmo par; caminho acima de MAX_PATH.
// Não cobre: modelo com falha do motor (códigos 3 e 103) nem exceção virando 9 (precisa de motor que falhe de
// propósito; verificado só com motor falso, na revisão); falta de memória em qualquer ponto; junção, link,
// nome 8.3 e caixa diferenciada em disco; pasta com acento em disco; caminho relativo acima de MAX_PATH;
// \\localhost\C$; carga única de um par (não há contador de cargas); a checagem do caminho com barras normais
// confere só o conjunto do cache; uma carga extra passaria despercebida.
#include "TranslationCore.h"

#include <windows.h>

#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <cwctype>
#include <filesystem>
#include <fstream>
#include <string>
#include <thread>
#include <vector>

namespace fs = std::filesystem;

static int g_pass = 0;
static int g_fail = 0;
static int g_skip = 0;

static void Check(bool ok, const char* what) {
    std::printf("%s  %s\n", ok ? "PASS" : "FAIL", what);
    if (ok) g_pass++;
    else g_fail++;
}

static std::string Utf8(const std::wstring& w) {
    if (w.empty()) return std::string();
    int n = WideCharToMultiByte(CP_UTF8, 0, w.data(), static_cast<int>(w.size()), nullptr, 0, nullptr, nullptr);
    std::string s(static_cast<size_t>(n), '\0');
    WideCharToMultiByte(CP_UTF8, 0, w.data(), static_cast<int>(w.size()), &s[0], n, nullptr, nullptr);
    return s;
}

static std::wstring Absolute(const std::wstring& p) {
    DWORD n = GetFullPathNameW(p.c_str(), 0, nullptr, nullptr);
    if (n == 0) return p;
    std::wstring out(n, L'\0');
    DWORD got = GetFullPathNameW(p.c_str(), n, &out[0], nullptr);
    if (got == 0 || got >= n) return p;
    out.resize(got);
    return out;
}

// Caminho absoluto com barras invertidas, com \\?\ para o Win32 aceitar mais de MAX_PATH.
static std::wstring Prefixed(const std::wstring& p) {
    if (p.compare(0, 4, L"\\\\?\\") == 0) return p;
    return L"\\\\?\\" + p;
}

static std::wstring TempRoot() {
    wchar_t tmp[MAX_PATH];
    GetTempPathW(MAX_PATH, tmp);
    std::wstring t(tmp);
    while (!t.empty() && (t.back() == L'\\' || t.back() == L'/')) t.pop_back();
    return Absolute(t);
}

static std::vector<std::string> ReadLines(const std::wstring& path) {
    std::ifstream f(fs::path(path), std::ios::binary);
    std::vector<std::string> out;
    std::string line;
    while (std::getline(f, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        out.push_back(line);
    }
    return out;
}

// Apaga o que o teste criou, mesmo quando uma checagem falha. Não roda se o processo cair.
struct TempTree {
    std::vector<std::wstring> files;
    std::vector<std::wstring> dirs;
    static void Warn(const std::wstring& p) {
        DWORD e = GetLastError();
        if (e == ERROR_FILE_NOT_FOUND || e == ERROR_PATH_NOT_FOUND) return;  // nunca foi criado
        std::fprintf(stderr, "aviso: não consegui apagar %ls (erro %lu)\n", p.c_str(), static_cast<unsigned long>(e));
    }
    ~TempTree() {
        for (auto& f : files) if (!DeleteFileW(Prefixed(f).c_str())) Warn(f);
        for (size_t i = dirs.size(); i-- > 0;) if (!RemoveDirectoryW(Prefixed(dirs[i]).c_str())) Warn(dirs[i]);
    }
};

// Cria `to` como link físico de `from`, ou cópia se o link falhar. Registra antes para limpar mesmo em falha.
static bool LinkOrCopy(const std::wstring& from, const std::wstring& to, TempTree& t) {
    t.files.push_back(to);
    std::wstring f = Prefixed(from), g = Prefixed(to);
    DeleteFileW(g.c_str());
    if (CreateHardLinkW(g.c_str(), f.c_str(), nullptr)) return true;
    return CopyFileW(f.c_str(), g.c_str(), FALSE) != 0;
}

// Copia o par de srcDir para dstDir. vocab.trg.spm só se existir na origem.
static bool CopyPair(const std::wstring& srcDir, const std::wstring& dstDir, TempTree& t) {
    bool ok = true;
    if (!LinkOrCopy(srcDir + L"\\model.bin", dstDir + L"\\model.bin", t)) ok = false;
    if (!LinkOrCopy(srcDir + L"\\vocab.src.spm", dstDir + L"\\vocab.src.spm", t)) ok = false;
    if (fs::exists(fs::path(srcDir) / "vocab.trg.spm")) {
        if (!LinkOrCopy(srcDir + L"\\vocab.trg.spm", dstDir + L"\\vocab.trg.spm", t)) ok = false;
    }
    return ok;
}

static const TcApi1* g_api = nullptr;

static int Get(const std::string& path, TcModel** h, std::string* err = nullptr) {
    char e[512] = {0};
    *h = nullptr;
    int rc = g_api->GetModel(path.c_str(), h, e, sizeof(e));
    if (err) *err = e;
    return rc;
}

static int Loaded(const std::string& path) { return g_api->Loaded(path.c_str()); }

// Traduz um texto. Devolve o código da API; out recebe a saída se der certo.
static int TranslateOne(TcModel* h, const std::string& text, std::string& out) {
    const char* in[1] = {text.c_str()};
    char* o[1] = {nullptr};
    char e[512] = {0};
    int rc = g_api->Translate(h, in, 1, o, e, sizeof(e));
    if (rc == 0 && o[0]) out = o[0];
    if (o[0]) g_api->Free(o[0]);
    return rc;
}

static std::string Lower(std::string s) {
    for (char& c : s) if (c >= 'A' && c <= 'Z') c = static_cast<char>(c - 'A' + 'a');
    return s;
}

int wmain(int argc, wchar_t** argv) {
    if (argc < 7) {
        std::fprintf(stderr, "uso: test_core <par A> <entrada> <saida> <par B> <par C> <par D>\n");
        return 2;
    }
    const std::wstring A = Absolute(argv[1]), B = Absolute(argv[4]), C = Absolute(argv[5]), D = Absolute(argv[6]);
    const std::string sA = Utf8(A), sB = Utf8(B), sC = Utf8(C), sD = Utf8(D);
    const std::vector<std::string> in = ReadLines(argv[2]);
    const std::vector<std::string> want = ReadLines(argv[3]);

    g_api = TC_GetApi(TC_API_VERSION_1);
    Check(g_api != nullptr, "TC_GetApi(1) devolve a tabela");
    if (!g_api) return 2;
    Check(TC_GetApi(999) == nullptr, "versão desconhecida devolve NULL");

    char ver[256] = {0};
    g_api->Version(ver, sizeof(ver));
    std::printf("versão: %s\n", ver);
    Check(std::strstr(ver, "motor mcmat") != nullptr, "Version informa o motor");

    TempTree tmp;

    // 1. Handles novos e variantes do caminho no mesmo modelo.
    TcModel *hA1 = nullptr, *hA2 = nullptr;
    int rc = Get(sA, &hA1);
    Check(rc == 0 && hA1 != nullptr, "carrega A");
    if (rc != 0) return 1;
    rc = Get(sA, &hA2);
    Check(rc == 0 && hA2 != nullptr && hA2 != hA1, "segundo GetModel de A devolve handle próprio");
    Check(g_api->LoadedCount() == 1, "um par no cache");

    const size_t sep = A.find_last_of(L'\\');
    std::wstring upper = A;
    for (auto& c : upper) c = static_cast<wchar_t>(std::towupper(c));
    std::wstring dotted = A.substr(0, sep) + L"\\.\\" + A.substr(sep + 1);
    const std::string variants[] = {sA + "\\", Utf8(upper), Utf8(dotted)};
    bool variantsOk = true;
    for (const auto& v : variants) {
        TcModel* h = nullptr;
        int r = Get(v, &h);
        if (!(r == 0 && h != nullptr && g_api->LoadedCount() == 1)) variantsOk = false;
        if (h) g_api->ReleaseModel(h);
    }
    Check(variantsOk, "variantes (barra final, maiúsculas, \\.\\) usam o mesmo modelo");

    // 2. Golden set com o handle de A.
    std::vector<const char*> ptrs;
    for (auto& s : in) ptrs.push_back(s.c_str());
    std::vector<char*> outs(in.size(), nullptr);
    char e[512] = {0};
    rc = g_api->Translate(hA2, ptrs.data(), static_cast<int>(ptrs.size()), outs.data(), e, sizeof(e));
    Check(rc == 0, "Translate do lote inteiro com o handle de A");
    size_t same = 0;
    for (size_t i = 0; i < outs.size(); i++) {
        std::string got = outs[i] ? outs[i] : "";
        if (i < want.size() && got == want[i]) same++;
        if (outs[i]) g_api->Free(outs[i]);
    }
    std::printf("linhas iguais ao golden: %zu de %zu\n", same, in.size());
    Check(!in.empty() && same == in.size() && in.size() == want.size(), "saída igual ao golden set");

    // 3. Falhas que não mexem no cache.
    TcModel* none = nullptr;
    std::string err;
    rc = Get(sA + "_nao_existe", &none, &err);
    Check(rc == 1 && none == nullptr && !err.empty(), "pasta inexistente: código 1 com mensagem");
    Check(g_api->LoadedCount() == 1, "pasta inexistente não mexe no cache");
    rc = Get("\xFF\xFE\\nada", &none, &err);
    Check(rc == 1 && none == nullptr, "caminho não UTF-8: código 1");

    // 4. Soltar duas vezes o handle A1 não tira a referência do handle A2 (outro dono do mesmo par).
    g_api->ReleaseModel(hA1);
    g_api->ReleaseModel(hA1);
    std::string t;
    rc = TranslateOne(hA2, "What do you want?", t);
    Check(rc == 0 && !t.empty(), "soltar A1 duas vezes não tira a referência de A2");
    Check(Loaded(sA) == 1, "A continua no cache com A2 vivo");
    rc = g_api->Translate(hA2, nullptr, 0, nullptr, e, sizeof(e));
    Check(rc == 0, "Translate com count 0 e handle vivo devolve 0");
    rc = TranslateOne(hA1, "Hello", t);
    Check(rc == 1, "handle A1 solto não traduz mesmo com A no cache");

    // 5. Par com handle não sai; excedente sai quando o handle é solto.
    TcModel *hB = nullptr, *hC = nullptr, *hD = nullptr;
    rc = Get(sB, &hB);
    Check(rc == 0 && hB != nullptr, "carrega B");
    rc = Get(sC, &hC);
    Check(rc == 0 && hC != nullptr, "carrega C");
    rc = Get(sD, &hD);
    Check(rc == 0 && hD != nullptr, "carrega D");
    Check(g_api->LoadedCount() == 4 && Loaded(sA) == 1 && Loaded(sB) == 1 && Loaded(sC) == 1 && Loaded(sD) == 1,
          "com A, B, C e D seguros, nenhum sai: 4 pares");
    g_api->ReleaseModel(hB);
    Check(g_api->LoadedCount() == 3 && Loaded(sB) == 0 && Loaded(sA) == 1 && Loaded(sC) == 1 && Loaded(sD) == 1,
          "soltar B, que ficou sem handle, tira o excedente");

    // 6. LRU pela ordem de liberação: C solto primeiro, depois D, depois A. B entra e tira C.
    g_api->ReleaseModel(hC);
    g_api->ReleaseModel(hD);
    g_api->ReleaseModel(hA2);
    Check(g_api->LoadedCount() == 3, "soltar até o limite não tira ninguém");
    TcModel* hB2 = nullptr;
    rc = Get(sB, &hB2);
    Check(rc == 0 && g_api->LoadedCount() == 3 && Loaded(sC) == 0 && Loaded(sA) == 1 && Loaded(sD) == 1 && Loaded(sB) == 1,
          "LRU pela liberação: entra B e sai C, o primeiro solto");
    g_api->ReleaseModel(hB2);

    // 7. Handle solto não traduz.
    rc = TranslateOne(hC, "Hello", t);
    Check(rc == 1, "handle solto não traduz: código 1");
    rc = g_api->Translate(hC, nullptr, 0, nullptr, e, sizeof(e));
    Check(rc == 1, "handle solto com count 0 também devolve código 1");

    // 8. Falhas com o cache cheio: nenhuma expulsa ninguém.
    std::wstring emptyDir = TempRoot() + L"\\tc_test_vazio";
    tmp.dirs.push_back(emptyDir);
    CreateDirectoryW(Prefixed(emptyDir).c_str(), nullptr);
    rc = Get(Utf8(emptyDir), &none, &err);
    Check(rc == 2 && none == nullptr, "pasta sem modelo: código 2");
    Check(g_api->LoadedCount() == 3, "pasta sem modelo não expulsa ninguém");

    std::wstring badDir = TempRoot() + L"\\tc_test_corrompido";
    tmp.dirs.push_back(badDir);
    std::error_code ec;
    fs::create_directories(fs::path(badDir), ec);
    if (!ec) {
        tmp.files.push_back(badDir + L"\\model.bin");
        {
            std::ofstream m(fs::path(badDir) / "model.bin", std::ios::binary);
            m << "isto nao e um modelo";
        }
        LinkOrCopy(A + L"\\vocab.src.spm", badDir + L"\\vocab.src.spm", tmp);
        if (fs::exists(fs::path(A) / "vocab.trg.spm")) LinkOrCopy(A + L"\\vocab.trg.spm", badDir + L"\\vocab.trg.spm", tmp);
        rc = Get(Utf8(badDir), &none, &err);
        Check(rc == 2 && none == nullptr && err.find("falha ao carregar") != std::string::npos,
              "model.bin corrompido: código 2 com mensagem de carga");
        Check(g_api->LoadedCount() == 3 && Loaded(sA) == 1 && Loaded(sB) == 1 && Loaded(sD) == 1,
              "carga que falhou não expulsa ninguém");
    } else {
        std::printf("PULADO  model.bin corrompido: não foi possível criar a pasta de teste\n");
        g_skip++;
    }

    // 9. Carga concorrente do mesmo par (C está fora do cache).
    TcModel *t1 = nullptr, *t2 = nullptr;
    int r1 = -1, r2 = -1;
    std::thread th1([&] { r1 = Get(sC, &t1); });
    std::thread th2([&] { r2 = Get(sC, &t2); });
    th1.join();
    th2.join();
    Check(r1 == 0 && r2 == 0 && t1 != nullptr && t2 != nullptr && t1 != t2, "dois threads pedem C: cada um recebe handle");
    Check(Loaded(sC) == 1 && g_api->LoadedCount() <= 3, "C está no cache e o limite é respeitado");
    std::string o1, o2;
    int x1 = TranslateOne(t1, "Hello", o1);
    int x2 = TranslateOne(t2, "Hello", o2);
    Check(x1 == 0 && x2 == 0 && o1 == o2 && !o1.empty(), "os dois handles traduzem igual");
    g_api->ReleaseModel(t1);
    g_api->ReleaseModel(t2);

    // 10. Soltar o handle durante uma tradução: o par não sai enquanto a tradução roda (inUse).
    {
        TcModel *ha = nullptr, *hb = nullptr, *hc = nullptr, *hd = nullptr;
        int ra = Get(sA, &ha), rb = Get(sB, &hb), rc2 = Get(sC, &hc), rd = Get(sD, &hd);
        Check(ra == 0 && rb == 0 && rc2 == 0 && rd == 0, "carrega A, B, C e D (quatro pares em uso)");
        std::vector<std::string> big;
        for (int k = 0; k < 8; k++) big.insert(big.end(), in.begin(), in.end());
        std::vector<const char*> bigPtrs;
        for (auto& x : big) bigPtrs.push_back(x.c_str());
        std::vector<char*> bigOut(bigPtrs.size(), nullptr);
        std::atomic<bool> done{false};
        int rT = -1;
        char eT[512] = {0};
        std::thread tr([&] {
            rT = g_api->Translate(ha, bigPtrs.data(), static_cast<int>(bigPtrs.size()), bigOut.data(), eT, sizeof(eT));
            done.store(true);
        });
        std::this_thread::sleep_for(std::chrono::milliseconds(200));
        bool inProgress = !done.load();
        g_api->ReleaseModel(ha);
        Check(inProgress, "a tradução ainda roda quando o handle é solto (teste válido)");
        Check(Loaded(sA) == 1, "soltar o handle durante a tradução não tira o par do cache");
        tr.join();
        Check(Loaded(sA) == 0 && g_api->LoadedCount() == 3, "ao terminar a tradução, o par solto sai do cache (excedente)");
        size_t filled = 0;
        for (auto o : bigOut) if (o) filled++;
        for (auto o : bigOut) if (o) g_api->Free(o);
        Check(rT == 0 && filled == bigPtrs.size(), "a tradução termina com todas as linhas");
        g_api->ReleaseModel(hb);
        g_api->ReleaseModel(hc);
        g_api->ReleaseModel(hd);
    }

    // 11. Caminho acima de MAX_PATH, com barras invertidas e com barras normais.
    std::wstring longDir = TempRoot() + L"\\tc_longo_" + std::wstring(240, L'x');
    tmp.dirs.push_back(longDir);
    bool made = CreateDirectoryW(Prefixed(longDir).c_str(), nullptr) != 0 || GetLastError() == ERROR_ALREADY_EXISTS;
    if (!made || !CopyPair(A, longDir, tmp)) {
        std::printf("PULADO  caminho longo: não foi possível criar a pasta de teste\n");
        g_skip++;
    } else {
        std::string back = Utf8(longDir);
        std::string fwd = back;
        for (auto& c : fwd) if (c == '\\') c = '/';
        TcModel *lg = nullptr, *lg2 = nullptr;
        rc = Get(back, &lg);
        Check(rc == 0 && lg != nullptr, "caminho longo (acima de MAX_PATH) carrega");
        Check(Loaded(back) == 1, "caminho longo fica no cache");
        const int countBefore = g_api->LoadedCount();
        const int snap[4] = {Loaded(sA), Loaded(sB), Loaded(sC), Loaded(sD)};
        int r3 = Get(fwd, &lg2);
        bool sameSet = g_api->LoadedCount() == countBefore && Loaded(sA) == snap[0] && Loaded(sB) == snap[1] &&
                       Loaded(sC) == snap[2] && Loaded(sD) == snap[3];
        Check(r3 == 0 && lg2 != nullptr && Loaded(fwd) == 1 && sameSet,
              "caminho longo com barras normais: o cache não muda (mesmo modelo)");
        if (lg) g_api->ReleaseModel(lg);
        if (lg2) g_api->ReleaseModel(lg2);
    }

    std::printf("RESULTADO: %s (%d ok, %d falhas, %d pulados)\n",
                g_fail ? "FALHOU" : (g_skip ? "OK COM PULADOS" : "OK"), g_pass, g_fail, g_skip);
    if (g_fail) return 1;
    return g_skip ? 3 : 0;
}
