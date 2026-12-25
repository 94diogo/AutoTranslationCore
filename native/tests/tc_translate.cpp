// Traduz um arquivo linha a linha com um par e imprime o resultado (uma linha por entrada).
// Uso: tc_translate <pasta do par> <entrada.txt>
#include "TranslationCore.h"

#include <cstdio>
#include <fstream>
#include <string>
#include <vector>
#include <windows.h>

static std::string ToUtf8(const wchar_t* w) {
    int n = WideCharToMultiByte(CP_UTF8, 0, w, -1, nullptr, 0, nullptr, nullptr);
    std::string s(static_cast<size_t>(n > 0 ? n - 1 : 0), '\0');
    if (n > 1) WideCharToMultiByte(CP_UTF8, 0, w, -1, &s[0], n, nullptr, nullptr);
    return s;
}

int wmain(int argc, wchar_t** argv) {
    if (argc < 3) { std::fprintf(stderr, "uso: tc_translate <pasta do par> <entrada.txt>\n"); return 2; }
    const TcApi1* api = TC_GetApi(TC_API_VERSION_1);
    if (!api) { std::fprintf(stderr, "API v1 indisponível\n"); return 1; }

    std::ifstream f(argv[2], std::ios::binary);
    if (!f) { std::fprintf(stderr, "não abriu a entrada\n"); return 1; }
    std::vector<std::string> in;
    std::string line;
    while (std::getline(f, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        in.push_back(line);
    }

    TcModel* m = nullptr;
    char err[512] = {0};
    const std::string dir = ToUtf8(argv[1]);
    if (api->GetModel(dir.c_str(), &m, err, sizeof(err)) != 0) { std::fprintf(stderr, "erro: %s\n", err); return 1; }

    std::vector<const char*> ptrs;
    for (auto& s : in) ptrs.push_back(s.c_str());
    std::vector<char*> outs(in.size(), nullptr);
    int rc = api->Translate(m, ptrs.data(), static_cast<int>(ptrs.size()), outs.data(), err, sizeof(err));
    if (rc != 0) {
        std::fprintf(stderr, "erro: %s\n", err);
        api->ReleaseModel(m);
        return 1;
    }
    for (size_t i = 0; i < outs.size(); i++) {
        std::printf("%s\n", outs[i] ? outs[i] : "");
        api->Free(outs[i]);
    }
    api->ReleaseModel(m);
    return 0;
}
