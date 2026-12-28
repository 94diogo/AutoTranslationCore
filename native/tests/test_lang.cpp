// Testes da API v2 (InstallLanguage). Não precisa de modelo: só lê TranslationCore.ini.
// Roda numa pasta temporária, com a mesma estrutura do jogo (Data\SKSE\Plugins\TranslationCore).
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include "TranslationCore.h"

#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>

static int g_pass = 0;
static int g_fail = 0;

static void Check(bool ok, const char* what) {
    if (ok) {
        g_pass++;
        std::printf("ok   %s\n", what);
    } else {
        g_fail++;
        std::printf("FAIL %s\n", what);
    }
}

static const char* const kSub = "Data\\SKSE\\Plugins\\TranslationCore";
static const char* const kIni = "Data\\SKSE\\Plugins\\TranslationCore\\TranslationCore.ini";
static const char* const kLog = "Data\\SKSE\\Plugins\\TranslationCore\\TranslationCore.log";

static void WriteFile(const char* path, const std::string& bytes) {
    std::ofstream f(path, std::ios::binary | std::ios::trunc);
    f << bytes;
}

static void RemoveIfExists(const char* path) { DeleteFileA(path); }

static long FileSize(const char* path) {
    WIN32_FILE_ATTRIBUTE_DATA d{};
    if (!GetFileAttributesExA(path, GetFileExInfoStandard, &d)) return -1;
    return static_cast<long>(d.nFileSizeLow);
}

static int Lang(const TcApi2* api, std::string& out, std::string* err = nullptr) {
    char buf[64] = {0};
    char e[256] = {0};
    buf[0] = 'X';  // provar que a função zera out em erro
    int rc = api->InstallLanguage(buf, sizeof(buf), e, sizeof(e));
    out = buf;
    if (err) *err = e;
    return rc;
}

int main() {
    const TcApi2* api = reinterpret_cast<const TcApi2*>(TC_GetApi(TC_API_VERSION_2));
    Check(api != nullptr, "TC_GetApi(2) devolve a tabela");
    if (!api) return 2;

    // A v1 continua igual: mesma tabela, mesmo Version.
    const TcApi1* v1 = TC_GetApi(TC_API_VERSION_1);
    Check(v1 != nullptr && v1->Version != nullptr, "TC_GetApi(1) continua valendo");
    Check(reinterpret_cast<const TcApi1*>(api) == &api->v1, "v2 começa com a tabela v1 no mesmo endereço");
    char ver[256] = {0};
    Check(api->v1.Version(ver, sizeof(ver)) > 0 && std::strstr(ver, "motor mcmat") != nullptr,
          "v2.v1.Version funciona");
    Check(TC_GetApi(3) == nullptr, "versão 3 não existe");

    // Pasta temporária com a estrutura do jogo.
    char oldDir[MAX_PATH] = {0};
    GetCurrentDirectoryA(MAX_PATH, oldDir);
    char tmp[MAX_PATH] = {0};
    GetTempPathA(MAX_PATH, tmp);
    std::string root = std::string(tmp) + "tc_lang_test_" + std::to_string(GetCurrentProcessId());
    CreateDirectoryA(root.c_str(), nullptr);
    if (!SetCurrentDirectoryA(root.c_str())) {
        std::printf("FAIL nao foi possivel entrar na pasta temporaria\n");
        return 2;
    }
    CreateDirectoryA("Data", nullptr);
    CreateDirectoryA("Data\\SKSE", nullptr);
    CreateDirectoryA("Data\\SKSE\\Plugins", nullptr);
    CreateDirectoryA(kSub, nullptr);
    RemoveIfExists(kIni);
    RemoveIfExists(kLog);

    std::string out, err;

    // 1. Arquivo ausente: erro, out vazio, log gravado.
    int rc = Lang(api, out, &err);
    Check(rc == 1 && out.empty(), "ini ausente: rc 1 e out vazio");
    Check(err.find("ausente") != std::string::npos, "ini ausente: mensagem de erro");
    Check(FileSize(kLog) > 0, "ini ausente: entrada no TranslationCore.log");

    // 2. Os 20 tokens, cada um sozinho.
    const char* tokens[] = {
        "PTBR", "RUSSIAN", "JAPANESE", "CHINESE", "ENGLISH", "SPANISH", "KOREAN", "ITALIAN", "GERMAN", "FRENCH",
        "POLISH", "ARABIC", "URDU", "MARATHI", "CHINESE_TRADITIONAL", "VIETNAMESE", "ICELANDIC", "INDONESIAN",
        "HINDI", "BENGALI",
    };
    bool allTokens = true;
    for (const char* t : tokens) {
        WriteFile(kIni, std::string("[General]\r\nLanguage=") + t + "\r\n");
        std::string got;
        int r = Lang(api, got);
        if (!(r == 0 && got == t)) {
            allTokens = false;
            std::printf("     token %s: rc %d, out '%s'\n", t, r, got.c_str());
        }
    }
    Check(allTokens, "os 20 tokens são aceitos e devolvem o próprio código");

    // 3. Código desconhecido: erro, sem valor.
    WriteFile(kIni, "[General]\r\nLanguage=KLINGON\r\n");
    rc = Lang(api, out, &err);
    Check(rc == 3 && out.empty(), "código desconhecido: rc 3 e out vazio");
    Check(err.find("KLINGON") != std::string::npos, "código desconhecido: mensagem cita o valor");

    // 4. Minúsculas não valem (comparação exata).
    WriteFile(kIni, "[General]\r\nLanguage=ptbr\r\n");
    rc = Lang(api, out);
    Check(rc == 3, "minúsculas: rc 3 (comparação exata)");

    // 5. Chave vazia, chave ausente, seção errada.
    WriteFile(kIni, "[General]\r\nLanguage=\r\n");
    rc = Lang(api, out);
    Check(rc == 2 && out.empty(), "valor vazio: rc 2");
    WriteFile(kIni, "[General]\r\nOther=1\r\n");
    rc = Lang(api, out);
    Check(rc == 2, "chave ausente: rc 2");
    WriteFile(kIni, "[Other]\r\nLanguage=PTBR\r\n");
    rc = Lang(api, out);
    Check(rc == 2, "seção errada: rc 2 (Language fora de [General] não vale)");

    // 6. Espaços em volta, comentários, BOM, linha antes da seção.
    WriteFile(kIni, "; comentário\r\n# outro\r\n[General]\r\n   Language =   PTBR   \r\n");
    rc = Lang(api, out);
    Check(rc == 0 && out == "PTBR", "espaços e comentários: PTBR");
    WriteFile(kIni, std::string("\xEF\xBB\xBF[General]\r\nLanguage=RUSSIAN\r\n"));
    rc = Lang(api, out);
    Check(rc == 0 && out == "RUSSIAN", "BOM UTF-8 no início: RUSSIAN");
    WriteFile(kIni, "[General]\nLanguage=HINDI\n");  // fim de linha LF
    rc = Lang(api, out);
    Check(rc == 0 && out == "HINDI", "LF sem CR: HINDI");

    // 7. Buffer pequeno não corta: devolve erro.
    WriteFile(kIni, "[General]\r\nLanguage=CHINESE_TRADITIONAL\r\n");
    char small[4] = {0};
    char e2[128] = {0};
    rc = api->InstallLanguage(small, sizeof(small), e2, sizeof(e2));
    Check(rc == 1 && small[0] == '\0', "buffer pequeno: rc 1 e nada escrito");
    rc = api->InstallLanguage(nullptr, 0, e2, sizeof(e2));
    Check(rc == 1, "out NULL: rc 1");

    // 8. Erros acumulam no log (uma linha por erro).
    long before = FileSize(kLog);
    WriteFile(kIni, "[General]\r\nLanguage=NOPE\r\n");
    Lang(api, out);
    Check(FileSize(kLog) > before, "cada erro de código acrescenta linha ao log");

    // 9. Tudo é só leitura: nenhum modelo entra no cache.
    Check(api->v1.LoadedCount() == 0, "InstallLanguage não carrega modelo");

    // Limpeza: volta para a pasta antiga e apaga a temporária.
    SetCurrentDirectoryA(oldDir);
    RemoveIfExists(kIni);
    RemoveIfExists(kLog);
    RemoveDirectoryA(kSub);
    RemoveDirectoryA("Data\\SKSE\\Plugins");
    RemoveDirectoryA("Data\\SKSE");
    RemoveDirectoryA("Data");
    RemoveDirectoryA(root.c_str());

    std::printf("\n%d ok, %d falhas\n", g_pass, g_fail);
    return g_fail == 0 ? 0 : 1;
}
