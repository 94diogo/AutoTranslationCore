# Auto Translation Core: TranslationCore.dll (API C v1, cache de modelos por par).
#
# O motor (bergamot + Marian) vem da pasta translator/ do MCM Auto Translator. Este arquivo copia as
# definições e flags de compilação do motor, mais /EHs /EHc- no alvo inteiro (ver RESULTADOS, rodada 7). Assim o
# núcleo compila o motor com as mesmas opções, salvo a exceção, que precisa de /EHc- do lado do núcleo.
#
#   cmake -S native -B native/build -G Ninja -DCMAKE_BUILD_TYPE=Release -DMCMAT_ENGINE_DIR="C:/.../MCMAutoTranslator-github/translator"
#   cmake --build native/build --target TranslationCore test_core tc_translate
#
# Rodar a partir de um "Developer Command Prompt" (ver translator/env.cmd no MCM).
cmake_minimum_required(VERSION 3.21)

set(CMAKE_POLICY_DEFAULT_CMP0091 NEW)
set(CMAKE_POLICY_DEFAULT_CMP0077 NEW)
set(CMAKE_POLICY_VERSION_MINIMUM 3.5)
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded")

project(translation_core VERSION 0.3.1 LANGUAGES C CXX)

if(NOT MSVC)
  message(FATAL_ERROR "Build para MSVC (x64). Use um Developer Command Prompt.")
endif()
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

set(MCMAT_ENGINE_DIR "" CACHE PATH "Pasta translator/ do MCMAutoTranslator-github (fonte do motor)")
if(NOT MCMAT_ENGINE_DIR OR NOT EXISTS "${MCMAT_ENGINE_DIR}/CMakeLists.txt")
  message(FATAL_ERROR "Defina MCMAT_ENGINE_DIR apontando para a pasta translator/ do MCMAutoTranslator-github.")
endif()

# O motor é construído na mesma árvore, com a mesma receita. bergamot-translator-source, marian e ssplit vêm dele.
# O alvo mcmat_translator do engine não é usado: o núcleo compila as mesmas fontes dentro da sua própria DLL.
add_subdirectory(${MCMAT_ENGINE_DIR} ${CMAKE_BINARY_DIR}/engine EXCLUDE_FROM_ALL)

# Definições e flags do engine (ficam no escopo do diretório do engine, então são lidas aqui).
get_directory_property(ENG_DEFS DIRECTORY ${MCMAT_ENGINE_DIR} COMPILE_DEFINITIONS)
get_directory_property(ENG_CXXFLAGS DIRECTORY ${MCMAT_ENGINE_DIR} DEFINITION CMAKE_CXX_FLAGS)
get_directory_property(ENG_CXXFLAGS_REL DIRECTORY ${MCMAT_ENGINE_DIR} DEFINITION CMAKE_CXX_FLAGS_RELEASE)
separate_arguments(ENG_CXXFLAGS_LIST NATIVE_COMMAND "${ENG_CXXFLAGS} ${ENG_CXXFLAGS_REL}")

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(TranslationCore SHARED
  src/TranslationCore.cpp
  src/mcmat_translator.cpp
  src/mcmat_sgemm.cpp
  include/TranslationCore.h
  include/mcmat_translator.h)
target_include_directories(TranslationCore PRIVATE include)
target_compile_definitions(TranslationCore PRIVATE ${ENG_DEFS})
target_compile_options(TranslationCore PRIVATE ${ENG_CXXFLAGS_LIST})
# /EHs /EHc-: o /EHsc de CMAKE_CXX_FLAGS faz o MSVC supor que extern "C" não lança; /EHc- desliga essa suposição
# para o núcleo (ver RESULTADOS, rodadas 6 e 7). O aviso D9025 que aparece é esperado.
target_compile_options(TranslationCore PRIVATE /EHs /EHc-)
target_compile_definitions(TranslationCore PRIVATE
  TC_BUILD_DLL
  MCMAT_STATIC_ENGINE
  "TC_VERSION_STRING=\"translation-core ${PROJECT_VERSION}\""
  "MCMAT_VERSION_STRING=\"motor mcmat 1.0.1\"")
target_link_libraries(TranslationCore PRIVATE bergamot-translator-source)
set_target_properties(TranslationCore PROPERTIES OUTPUT_NAME TranslationCore)

# Testes: API, cache, LRU, limite e golden set.
add_executable(test_core tests/test_core.cpp)
target_include_directories(test_core PRIVATE include)
target_link_libraries(test_core PRIVATE TranslationCore)

# Idioma da instalação (API v2, InstallLanguage). Não precisa de modelo.
add_executable(test_lang tests/test_lang.cpp)
target_include_directories(test_lang PRIVATE include)
target_link_libraries(test_lang PRIVATE TranslationCore)

# Tradução de um arquivo com um par (smoke test das línguas novas).
add_executable(tc_translate tests/tc_translate.cpp)
target_include_directories(tc_translate PRIVATE include)
target_link_libraries(tc_translate PRIVATE TranslationCore)
