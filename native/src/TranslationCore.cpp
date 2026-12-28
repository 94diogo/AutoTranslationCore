// Auto Translation Core, API v1: cache de modelos por par sobre o motor mcmat (bergamot + Marian).
//
// Modelo do cache (docs/DESIGN.md, seções 3 e 5):
// - um modelo por par dentro do processo;
// - cada GetModel devolve um handle novo. O handle é um número que só cresce (nunca se reaproveita),
//   guardado em g_refs. Soltar um handle que já foi solto não faz nada, e não tira a referência de outro dono;
// - m->refs conta os handles vivos de um modelo; m->inUse conta Translate em andamento neste modelo;
// - no máximo kMaxLoaded pares no cache, salvo quando todos estão em uso; sai o par com refs == 0, inUse == 0 e uso mais antigo (LRU);
// - a carga acontece fora de g_mu. O motor tem uma trava própria (apiMutex) que segura a tradução
//   inteira, então um pedido de carga espera a tradução de outro par (RESULTADOS-ETAPA1.md, 4.1).
//
// Trava: g_mu protege o mapa, g_refs e os contadores. Translate toma g_mu antes e depois de m->run,
// nunca dentro. Nenhuma função toma m->run dentro de g_mu.
//
// Os globais são alocados e nunca destruídos: se um destruidor global chamasse mcmat_unload na saída do
// processo, o programa caía ao fechar com modelo no cache. Isso não protege de descarga da DLL com tradução
// em andamento; essa situação não está coberta (RESULTADOS-ETAPA1.md).

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include "TranslationCore.h"

#include "mcmat_translator.h"

#include <atomic>
#include <condition_variable>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <exception>
#include <filesystem>
#include <fstream>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <vector>

#ifndef TC_VERSION_STRING
#define TC_VERSION_STRING "translation-core 0.1.0"
#endif

struct TcModel {
    std::string key;                    // caminho final sem prefixo, minúsculo (Windows não diferencia caixa)
    mcmat_model* engine = nullptr;      // NULL antes do carregamento e depois da descarga
    int refs = 0;                       // handles vivos deste modelo (um por GetModel não solto)
    int inUse = 0;                      // Translate em andamento; só Translate mexe nisto
    bool loading = false;               // true enquanto um thread carrega este par
    std::atomic<bool> broken{false};    // o motor falhou em Translate: recarrega quando ninguém usa
    unsigned long long lastUse = 0;     // para o LRU
    std::mutex run;                     // um Translate por vez neste modelo

    TcModel() = default;
    TcModel(const TcModel&) = delete;
    TcModel& operator=(const TcModel&) = delete;
    ~TcModel() {
        if (engine) mcmat_unload(engine);
    }
};

namespace {

constexpr int kMaxLoaded = 3;
constexpr int kErrInternal = 9;
constexpr int kEngineBase = 100;     // código do motor r vira kEngineBase + r
constexpr size_t kLongPath = 240;    // acima disto, o caminho recebe o prefixo \\?\ (limite de MAX_PATH)

using Entry = std::unique_ptr<TcModel>;
using Dead = std::vector<Entry>;     // modelos tirados do mapa; a descarga acontece fora de g_mu
using RefMap = std::map<uint64_t, TcModel*>;

// Alocados e nunca destruídos (ver o cabeçalho do arquivo).
std::mutex& g_mu = *new std::mutex;
std::condition_variable& g_cv = *new std::condition_variable;
std::map<std::string, Entry>& g_models = *new std::map<std::string, Entry>;
RefMap& g_refs = *new RefMap;
uint64_t g_nextRef = 1;              // handle 0 nunca é usado (NULL)
unsigned long long g_tick = 0;

TcModel* HandleOf(uint64_t id) { return reinterpret_cast<TcModel*>(static_cast<uintptr_t>(id)); }
uint64_t IdOf(const TcModel* h) { return static_cast<uint64_t>(reinterpret_cast<uintptr_t>(h)); }

void SetErr(char* err, int errlen, const char* msg) {
    if (!err || errlen <= 0) return;
    size_t n = std::strlen(msg);
    if (n > static_cast<size_t>(errlen - 1)) {
        n = static_cast<size_t>(errlen - 1);
        while (n > 0 && (static_cast<unsigned char>(msg[n]) & 0xC0) == 0x80) n--;  // não corta UTF-8 no meio
    }
    std::memcpy(err, msg, n);
    err[n] = '\0';
}

void SetErr(char* err, int errlen, const std::string& msg) { SetErr(err, errlen, msg.c_str()); }

std::string Utf8(const std::filesystem::path& p) { return p.u8string(); }

std::string WideToUtf8(const std::wstring& w) {
    if (w.empty()) return std::string();
    int n = WideCharToMultiByte(CP_UTF8, 0, w.data(), static_cast<int>(w.size()), nullptr, 0, nullptr, nullptr);
    std::string s(static_cast<size_t>(n), '\0');
    WideCharToMultiByte(CP_UTF8, 0, w.data(), static_cast<int>(w.size()), &s[0], n, nullptr, nullptr);
    return s;
}

// Resolve a pasta como o Windows a enxerga: caminho absoluto e normalizado, sem junção, link, barra final
// ou nome 8.3. loadPath é o caminho para abrir o modelo (com \\?\ quando é longo). key é o caminho sem
// prefixo, em minúsculas. Caminho local e o mesmo caminho por compartilhamento (\\localhost\C$) geram
// chaves diferentes: limitação documentada.
bool ResolveDir(const char* dir, std::string& loadPath, std::string& key, std::string& err) {
    int n = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, dir, -1, nullptr, 0);
    if (n <= 0) { err = "caminho UTF-8 inválido"; return false; }
    std::wstring w(static_cast<size_t>(n), L'\0');
    MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, dir, -1, &w[0], n);
    w.resize(static_cast<size_t>(n - 1));

    // Absoluto e normalizado antes de qualquer prefixo: \\?\ desliga a normalização do Windows.
    DWORD need = GetFullPathNameW(w.c_str(), 0, nullptr, nullptr);
    if (need > 0) {
        std::vector<wchar_t> fbuf(static_cast<size_t>(need) + 1);
        DWORD got = GetFullPathNameW(w.c_str(), static_cast<DWORD>(fbuf.size()), fbuf.data(), nullptr);
        if (got > 0 && got < fbuf.size()) w.assign(fbuf.data(), got);
    }

    std::wstring open = w;
    if (w.size() >= kLongPath && w.compare(0, 4, L"\\\\?\\") != 0) {
        if (w.compare(0, 2, L"\\\\") == 0) open = L"\\\\?\\UNC\\" + w.substr(2);
        else open = L"\\\\?\\" + w;
    }

    HANDLE h = CreateFileW(open.c_str(), 0, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           nullptr, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, nullptr);
    if (h == INVALID_HANDLE_VALUE) { err = std::string("pasta inexistente: ") + dir; return false; }
    // Fecha o handle em qualquer saída, inclusive se a alocação do buffer lançar bad_alloc.
    struct HandleCloser {
        HANDLE h;
        ~HandleCloser() { CloseHandle(h); }
    } closer{h};

    std::vector<wchar_t> buf(1024);
    DWORD len = GetFinalPathNameByHandleW(h, buf.data(), static_cast<DWORD>(buf.size()), FILE_NAME_NORMALIZED);
    if (len >= buf.size()) {
        buf.resize(static_cast<size_t>(len) + 1);
        len = GetFinalPathNameByHandleW(h, buf.data(), static_cast<DWORD>(buf.size()), FILE_NAME_NORMALIZED);
    }
    // Se o Windows não devolver o caminho final (alguns discos virtuais), usa o caminho de abertura, que já
    // tem o prefixo \\?\ quando é longo. O código seguinte espera esse prefixo.
    std::wstring fin = (len > 0 && len < buf.size()) ? std::wstring(buf.data(), len) : open;  // o Windows devolve o caminho com prefixo de caminho longo
    std::wstring plain = fin;
    if (plain.compare(0, 8, L"\\\\?\\UNC\\") == 0) plain = L"\\\\" + plain.substr(8);
    else if (plain.compare(0, 4, L"\\\\?\\") == 0) plain = plain.substr(4);

    std::wstring low = plain;
    CharLowerBuffW(&low[0], static_cast<DWORD>(low.size()));
    loadPath = WideToUtf8(fin.size() >= kLongPath ? fin : plain);
    key = WideToUtf8(low);
    return true;
}

// Confere os arquivos antes de qualquer mudança no cache: pedido com pasta errada não expulsa ninguém.
int CheckPairFiles(const std::string& dir, std::string& err) {
    namespace fs = std::filesystem;
    fs::path base = fs::u8path(dir);
    std::error_code ec;
    if (!fs::exists(base / "model.bin", ec)) { err = "modelo ausente: " + Utf8(base / "model.bin"); return 2; }
    if (!fs::exists(base / "vocab.src.spm", ec)) { err = "vocabulário ausente: " + Utf8(base / "vocab.src.spm"); return 2; }
    return 0;
}

// Pares no cache, sem contar os que estão carregando.
int CountLoadedLocked() {
    int n = 0;
    for (auto& kv : g_models) {
        if (!kv.second->loading) n++;
    }
    return n;
}

// Modelo sem handles e sem Translate, sem carga em andamento, com o uso mais antigo; nullptr se não houver.
TcModel* PickVictimLocked() {
    TcModel* victim = nullptr;
    for (auto& kv : g_models) {
        TcModel* m = kv.second.get();
        if (m->refs == 0 && m->inUse == 0 && !m->loading && (!victim || m->lastUse < victim->lastUse)) victim = m;
    }
    return victim;
}

// Tira do mapa. O objeto vai para `dead` e é descarregado fora de g_mu.
void EraseLocked(const std::string& key, Dead& dead) {
    auto it = g_models.find(key);
    if (it == g_models.end()) return;
    dead.push_back(std::move(it->second));  // push_back antes de mexer no mapa: se falhar, nada mudou
    g_models.erase(it);
}

// Sai do cache se ninguém o usa e (está com falha ou o cache passou do limite).
void DropIfIdleLocked(TcModel* m, Dead& dead) {
    if (m->refs == 0 && m->inUse == 0 && (m->broken.load() || CountLoadedLocked() > kMaxLoaded)) {
        EraseLocked(m->key, dead);
    }
}

void UnloadDead(Dead& dead) {
    for (auto& m : dead) {
        if (m->engine) {
            mcmat_unload(m->engine);
            m->engine = nullptr;
        }
    }
    dead.clear();
}

// Desfaz a entrada em carregamento se a função sair antes de confirmar (exceção, por exemplo).
// A entrada pode já ter motor carregado (exceção depois de LoadEngine), então ela sai do mapa sob g_mu
// e é destruída fora dele: o destruidor descarrega o motor, e isso espera a tradução em andamento.
struct LoadGuard {
    std::string key;
    bool active = false;
    ~LoadGuard() {
        if (!active) return;
        Entry dead;
        {
            std::lock_guard<std::mutex> lock(g_mu);
            auto it = g_models.find(key);
            if (it != g_models.end() && it->second->loading) {
                dead = std::move(it->second);  // troca de dono de unique_ptr: não aloca
                g_models.erase(it);
            }
            g_cv.notify_all();
        }
    }  // dead é destruído aqui, fora de g_mu
};

// Abre o par: model.bin, vocab.src.spm e vocab.trg.spm (ou o mesmo vocab para os dois).
int LoadEngine(const std::string& dir, TcModel* m, std::string& err) {
    namespace fs = std::filesystem;
    fs::path base = fs::u8path(dir);
    fs::path vtrg = base / "vocab.trg.spm";
    std::error_code ec;
    if (!fs::exists(vtrg, ec)) vtrg = base / "vocab.src.spm";

    char buf[512] = {0};
    std::string m8 = Utf8(base / "model.bin");
    std::string s8 = Utf8(base / "vocab.src.spm");
    std::string t8 = Utf8(vtrg);
    m->engine = mcmat_load(m8.c_str(), s8.c_str(), t8.c_str(), nullptr, buf, sizeof(buf));
    if (!m->engine) { err = std::string("falha ao carregar: ") + buf; return 2; }
    return 0;
}

int GetModelImpl(const char* pairDir, TcModel** out, char* err, int errlen) {
    if (out) *out = nullptr;  // zera antes de qualquer teste, como outputs[] em Translate
    if (!pairDir || !out) { SetErr(err, errlen, "argumento nulo"); return 1; }
    std::string loadPath, key, why;
    if (!ResolveDir(pairDir, loadPath, key, why)) { SetErr(err, errlen, why); return 1; }
    if (CheckPairFiles(loadPath, why) != 0) { SetErr(err, errlen, why); return 2; }

    Dead dead;
    LoadGuard guard;
    guard.key = key;
    TcModel* mine = nullptr;
    {
        std::unique_lock<std::mutex> lock(g_mu);
        for (;;) {
            auto it = g_models.find(key);
            if (it == g_models.end()) break;
            TcModel* m = it->second.get();
            if (m->loading) { g_cv.wait(lock); continue; }
            if (!m->broken.load()) {
                g_refs.emplace(g_nextRef, m);  // antes de contar: se faltar memória, nada muda
                *out = HandleOf(g_nextRef++);
                m->refs++;
                m->lastUse = ++g_tick;
                return 0;
            }
            if (m->refs > 0 || m->inUse > 0) {
                SetErr(err, errlen, "modelo com falha ainda em uso; solte as referências e peça de novo");
                return 3;
            }
            EraseLocked(key, dead);  // com falha e sem uso: recarrega abaixo
            break;
        }

        // Insere a entrada em carregamento na mesma seção crítica em que confirmou que ela não existe.
        auto up = std::make_unique<TcModel>();
        up->key = key;
        up->loading = true;
        mine = up.get();
        g_models.emplace(key, std::move(up));
        guard.active = true;
    }
    UnloadDead(dead);

    std::string loadErr;
    int rc = kErrInternal;
    try {
        rc = LoadEngine(loadPath, mine, loadErr);
    } catch (const std::exception&) {
        rc = kErrInternal;
        loadErr = "erro interno ao carregar";
    } catch (...) {
        rc = kErrInternal;
        loadErr = "erro interno ao carregar";
    }

    Dead evicted;
    {
        std::lock_guard<std::mutex> lock(g_mu);
        evicted.reserve(g_models.size() + 1);  // reserva antes de mudar estado
        if (rc == 0) {
            try {
                g_refs.emplace(g_nextRef, mine);  // o handle de quem pediu
            } catch (...) {
                rc = kErrInternal;
                loadErr = "sem memória para o handle";
            }
        }
        if (rc != 0) {
            EraseLocked(key, evicted);  // a entrada sai; a próxima chamada tenta de novo
            guard.active = false;
            g_cv.notify_all();
        } else {
            *out = HandleOf(g_nextRef++);
            mine->refs = 1;
            mine->loading = false;
            mine->lastUse = ++g_tick;
            // Só depois de carregar: abre espaço, tirando quem não tem uso e foi usado há mais tempo.
            while (CountLoadedLocked() > kMaxLoaded) {
                TcModel* v = PickVictimLocked();
                if (!v) break;  // todos em uso: fica acima do limite
                EraseLocked(v->key, evicted);
            }
            guard.active = false;
            g_cv.notify_all();
        }
    }
    UnloadDead(evicted);
    if (rc != 0) {
        SetErr(err, errlen, loadErr);
        return rc;
    }
    return 0;
}

void ReleaseModelImpl(TcModel* handle) {
    if (!handle) return;
    Dead dead;
    dead.reserve(1);  // antes da trava: a limpeza abaixo não aloca. Se faltar memória aqui, nada muda e o handle continua vivo.
    {
        std::lock_guard<std::mutex> lock(g_mu);
        auto it = g_refs.find(IdOf(handle));
        if (it == g_refs.end()) return;  // handle já solto ou nunca emitido: ignora
        TcModel* m = it->second;
        g_refs.erase(it);
        if (m->refs > 0) m->refs--;
        m->lastUse = ++g_tick;
        DropIfIdleLocked(m, dead);
    }
    UnloadDead(dead);
}

// Desfaz o uso de um Translate ao sair da função, por retorno ou por exceção. dead já está reservado.
struct InUseGuard {
    TcModel* m;
    Dead& dead;
    ~InUseGuard() {
        {
            std::lock_guard<std::mutex> lock(g_mu);
            m->inUse--;
            m->lastUse = ++g_tick;
            DropIfIdleLocked(m, dead);
        }
        UnloadDead(dead);
    }
};

int TranslateImpl(TcModel* handle, const char* const* inputs, int count, char** outputs, char* err, int errlen) {
    // Zera antes de qualquer teste: em toda falha, outputs[] fica NULL, até com handle NULL.
    if (outputs && count > 0) {
        for (int i = 0; i < count; i++) outputs[i] = nullptr;
    }
    if (!handle) { SetErr(err, errlen, "referência nula"); return 1; }
    if (count < 0 || (count > 0 && (!inputs || !outputs))) { SetErr(err, errlen, "argumento inválido"); return 1; }
    {
        // Handle solto ou nunca emitido é erro mesmo com count == 0 (contrato do cabeçalho).
        std::lock_guard<std::mutex> lock(g_mu);
        if (g_refs.find(IdOf(handle)) == g_refs.end()) { SetErr(err, errlen, "referência inválida ou já solta"); return 1; }
    }
    if (count == 0) return 0;

    Dead dead;
    dead.reserve(1);  // reserva antes de marcar o uso: a limpeza ao sair não aloca
    TcModel* m = nullptr;
    {
        std::lock_guard<std::mutex> lock(g_mu);
        auto it = g_refs.find(IdOf(handle));
        if (it == g_refs.end()) { SetErr(err, errlen, "referência inválida ou já solta"); return 1; }
        m = it->second;
        m->inUse++;  // impede a saída do cache durante a chamada; o handle continua valendo
    }
    InUseGuard guard{m, dead};  // inUse é desfeito ao sair daqui, por retorno ou exceção

    int code = 0;
    const char* msg = "";
    char buf[512] = {0};
    {
        std::lock_guard<std::mutex> run(m->run);
        if (m->broken.load() || !m->engine) {
            code = 3;
            msg = "modelo com falha; peça de novo";
        } else {
            int er = 0;
            try {
                er = mcmat_translate(m->engine, inputs, count, outputs, buf, sizeof(buf));
            } catch (...) {
                // Exceção que escapou do motor (ex.: falta de memória no catch dele). Não passa daqui.
                er = -1;
            }
            if (er != 0) {
                for (int i = 0; i < count; i++) {
                    if (outputs[i]) { mcmat_free(outputs[i]); outputs[i] = nullptr; }
                }
                if (er == -1) {
                    m->broken.store(true);
                    code = kErrInternal;
                    msg = "exceção dentro do motor";
                } else {
                    // 2: estado de falha do motor; 3: contagem diferente; 5: exceção dentro do motor.
                    if (er == 2 || er == 3 || er == 5) m->broken.store(true);
                    code = kEngineBase + er;
                    msg = buf;
                }
            }
        }
    }

    if (code != 0) SetErr(err, errlen, msg);
    return code;
}

int LoadedImpl(const char* pairDir) {
    if (!pairDir) return 0;
    std::string loadPath, key, why;
    if (!ResolveDir(pairDir, loadPath, key, why)) return 0;
    std::lock_guard<std::mutex> lock(g_mu);
    auto it = g_models.find(key);
    return (it != g_models.end() && !it->second->loading) ? 1 : 0;
}

int VersionImpl(char* out, int outlen) {
    std::string s = std::string(TC_VERSION_STRING) + " / " + mcmat_version();
    SetErr(out, outlen, s);
    return static_cast<int>(s.size());
}

void FreeImpl(char* s) {
    if (s) mcmat_free(s);
}

int LoadedCountImpl() {
    std::lock_guard<std::mutex> lock(g_mu);
    return CountLoadedLocked();
}

// Nenhuma exceção sai pela API C. A mensagem vai para buffer fixo, sem alocar dentro do catch.
template <class F>
int Guarded(char* err, int errlen, F f) {
    try {
        return f();
    } catch (const std::exception& e) {
        char b[256];
        std::snprintf(b, sizeof(b), "erro interno: %s", e.what());
        SetErr(err, errlen, b);
        return kErrInternal;
    } catch (...) {
        SetErr(err, errlen, "erro interno desconhecido");
        return kErrInternal;
    }
}

int VersionW(char* out, int outlen) {
    try { return VersionImpl(out, outlen); } catch (...) { return 0; }
}
int GetModelW(const char* pairDir, TcModel** out, char* err, int errlen) {
    return Guarded(err, errlen, [&] { return GetModelImpl(pairDir, out, err, errlen); });
}
void ReleaseModelW(TcModel* m) {
    try { ReleaseModelImpl(m); } catch (...) {}
}
int TranslateW(TcModel* m, const char* const* inputs, int count, char** outputs, char* err, int errlen) {
    return Guarded(err, errlen, [&] { return TranslateImpl(m, inputs, count, outputs, err, errlen); });
}
void FreeW(char* s) {
    try { FreeImpl(s); } catch (...) {}
}
int LoadedCountW() {
    try { return LoadedCountImpl(); } catch (...) { return -1; }
}
int LoadedW(const char* pairDir) {
    try { return LoadedImpl(pairDir); } catch (...) { return 0; }
}

const TcApi1 kApi1 = {
    &VersionW,
    &GetModelW,
    &ReleaseModelW,
    &TranslateW,
    &FreeW,
    &LoadedCountW,
    &LoadedW,
};

// ---- API v2: idioma da instalação ----------------------------------------------------------------------------
// Caminho relativo ao diretório atual do processo (a pasta do jogo, quando o Skyrim carrega a DLL).

const char* const kLangIni = "Data\\SKSE\\Plugins\\TranslationCore\\TranslationCore.ini";
const char* const kLangLog = "Data\\SKSE\\Plugins\\TranslationCore\\TranslationCore.log";

// Tokens do MAT (MCMAutoTranslator native/src/main.cpp). Comparação exata, depois de tirar espaços.
const char* const kLangTokens[] = {
    "PTBR", "RUSSIAN", "JAPANESE", "CHINESE", "ENGLISH", "SPANISH", "KOREAN", "ITALIAN", "GERMAN", "FRENCH",
    "POLISH", "ARABIC", "URDU", "MARATHI", "CHINESE_TRADITIONAL", "VIETNAMESE", "ICELANDIC", "INDONESIAN",
    "HINDI", "BENGALI",
};

std::string TrimWs(const std::string& s) {
    const char* ws = " \t\r\n";
    size_t b = s.find_first_not_of(ws);
    if (b == std::string::npos) return std::string();
    size_t e = s.find_last_not_of(ws);
    return s.substr(b, e - b + 1);
}

// Acrescenta uma linha ao log do núcleo. Falha de escrita é ignorada: o erro já vai para err.
void AppendLangLog(const std::string& msg) {
    FILE* f = std::fopen(kLangLog, "ab");
    if (!f) return;
    std::fprintf(f, "%s\r\n", msg.c_str());
    std::fclose(f);
}

// Lê [General] Language. Devolve 0 e o valor; 1 se o arquivo não abre; 2 se falta a seção, a chave ou o valor.
int ReadLanguageKey(std::string& value, std::string& why) {
    std::ifstream in(kLangIni, std::ios::binary);
    if (!in) {
        why = std::string("arquivo ausente ou ilegível: ") + kLangIni;
        return 1;
    }
    std::string line, section;
    bool firstLine = true;
    bool found = false;
    while (std::getline(in, line)) {
        if (firstLine) {  // BOM UTF-8 (o Bloco de Notas grava assim)
            firstLine = false;
            if (line.size() >= 3 && static_cast<unsigned char>(line[0]) == 0xEF &&
                static_cast<unsigned char>(line[1]) == 0xBB && static_cast<unsigned char>(line[2]) == 0xBF) {
                line.erase(0, 3);
            }
        }
        line = TrimWs(line);
        if (line.empty() || line[0] == ';' || line[0] == '#') continue;
        if (line[0] == '[') {
            size_t close = line.find(']');
            section = (close == std::string::npos) ? std::string() : TrimWs(line.substr(1, close - 1));
            continue;
        }
        if (section != "General") continue;
        size_t eq = line.find('=');
        if (eq == std::string::npos || TrimWs(line.substr(0, eq)) != "Language") continue;
        value = TrimWs(line.substr(eq + 1));
        found = true;
        break;
    }
    if (!found || value.empty()) {
        why = "chave [General] Language ausente ou vazia em TranslationCore.ini";
        return 2;
    }
    return 0;
}

int InstallLanguageImpl(char* out, int outlen, char* err, int errlen) {
    if (out && outlen > 0) out[0] = '\0';
    if (!out || outlen <= 0) { SetErr(err, errlen, "argumento nulo"); return 1; }
    std::string value, why;
    int rc = ReadLanguageKey(value, why);
    if (rc == 0) {
        bool known = false;
        for (const char* token : kLangTokens) {
            if (value == token) { known = true; break; }
        }
        if (!known) {
            why = "código de idioma desconhecido em TranslationCore.ini: " + value;
            rc = 3;
        }
    }
    if (rc == 0 && value.size() + 1 > static_cast<size_t>(outlen)) {
        why = "buffer pequeno para o código de idioma";
        rc = 1;
    }
    if (rc != 0) {
        SetErr(err, errlen, why);
        AppendLangLog("TranslationCore: " + why);
        return rc;
    }
    std::memcpy(out, value.c_str(), value.size() + 1);
    return 0;
}

int InstallLanguageW(char* out, int outlen, char* err, int errlen) {
    return Guarded(err, errlen, [&] { return InstallLanguageImpl(out, outlen, err, errlen); });
}

// v2 = v1 (primeiro campo, sem mudança) + InstallLanguage.
const TcApi2 kApi2 = {
    {
        &VersionW,
        &GetModelW,
        &ReleaseModelW,
        &TranslateW,
        &FreeW,
        &LoadedCountW,
        &LoadedW,
    },
    &InstallLanguageW,
};

}  // namespace

extern "C" TC_API const TcApi1* TC_GetApi(int version) {
    if (version == TC_API_VERSION_1) return &kApi1;
    if (version == TC_API_VERSION_2) return &kApi2.v1;  // o endereço é o mesmo de &kApi2
    return nullptr;
}
