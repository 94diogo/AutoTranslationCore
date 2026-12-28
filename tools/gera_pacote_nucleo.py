"""Monta o pacote do núcleo para um idioma de destino, com FOMOD de origens.

Uso:
  python tools/gera_pacote_nucleo.py <destino> --saida <pasta> [--versao 0.1.0]

<destino> é o código do idioma de destino (ar, ur, mr, zh_hant, ...). O pacote traz:
  - SKSE/Plugins/TranslationCore/TranslationCore.dll (native/build/)
  - models/en-<destino> e models/<destino>-en (sempre instalados: o inglês é o pivô)
  - models/<origem>-en para cada origem da v1 (opcional, todas marcadas por padrão)
  - LICENSE (MPL-2.0), THIRD-PARTY.txt (avisos de licença das bibliotecas da DLL, de licenses/) e models/SOURCES.md (registro e licença dos modelos)
  - fomod/info.xml e fomod/ModuleConfig.xml

Não entram o lex.bin (o núcleo não usa o shortlist) nem os modelos de outros idiomas.
O pacote é montado na pasta de saída e depois zipado; nada é publicado.
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import sys
import zipfile
from xml.sax.saxutils import escape

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELOS = os.path.join(RAIZ, "models")
DLL = os.path.join(RAIZ, "native", "build", "TranslationCore.dll")
LICENCA = os.path.join(RAIZ, "LICENSE")
AVISOS = os.path.join(RAIZ, "licenses", "THIRD-PARTY.txt")
LICENCAS_FONTES = os.path.join(RAIZ, "licenses", "fontes")
DEST_BASE = "SKSE\\Plugins\\TranslationCore"

# Origens da v1 (todas com par X-en pronto e testado em golden/origens-novas/).
# pl fica de fora: polonês é só destino (memória do projeto).
ORIGENS = {
    "de": "Alemão", "es": "Espanhol", "fr": "Francês", "it": "Italiano",
    "ja": "Japonês", "ko": "Coreano", "pt": "Português", "ru": "Russo",
    "zh": "Chinês simplificado",
    "ar": "Árabe", "ur": "Urdu", "mr": "Marathi", "zh_hant": "Chinês tradicional",
    "vi": "Vietnamita", "bn": "Bengali", "hi": "Hindi", "id": "Indonésio", "tr": "Turco",
    "is": "Islandês",
}
NOME_DESTINO = dict(ORIGENS, en="Inglês", pl="Polonês")

# Código de idioma que o pacote grava em TranslationCore.ini ([General] Language=). Tokens do MAT (main.cpp).
# tr (turco) não tem token no MAT: o pacote não sai para tr até o token existir.
TOKEN_IDIOMA = {
    "pt": "PTBR", "ru": "RUSSIAN", "ja": "JAPANESE", "zh": "CHINESE", "en": "ENGLISH",
    "es": "SPANISH", "ko": "KOREAN", "it": "ITALIAN", "de": "GERMAN", "fr": "FRENCH",
    "pl": "POLISH", "ar": "ARABIC", "ur": "URDU", "mr": "MARATHI", "zh_hant": "CHINESE_TRADITIONAL",
    "vi": "VIETNAMESE", "is": "ICELANDIC", "id": "INDONESIAN", "hi": "HINDI", "bn": "BENGALI",
}


def sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


# Origens em desenvolvimento: vazio. Decisão do autor (27/12): bn, hi, id e tr ficam no FOMOD.
# Teste sem nativo em docs/TESTE-QUALIDADE-ORIGENS.md (critério: tokens 100% e chrF ≥ 0,55).
EM_DESENVOLVIMENTO = set()


def origens_para(destino):
    """Origens opcionais do pacote: todos os idiomas publicados, menos o destino. En e pl não são origem."""
    return [o for o in ORIGENS if o != destino and o not in EM_DESENVOLVIMENTO]


def pares_do_pacote(destino):
    """en-X e X-en do destino (quando existem: en não tem en-en, pl não tem pl-en) e X-en de cada origem."""
    pares = []
    if destino != "en":
        pares.append(f"en-{destino}")
    if destino not in ("en", "pl"):
        pares.append(f"{destino}-en")
    return pares + [f"{o}-en" for o in origens_para(destino)]


def pasta_modelo(par):
    return os.path.join(MODELOS, par)


def conferir_entradas(destino):
    """Falha cedo: DLL, licença e todos os pares que o pacote vai levar precisam existir."""
    faltas = []
    for caminho in (DLL, LICENCA):
        if not os.path.isfile(caminho):
            faltas.append(caminho)
    if destino in FONTE_DESTINOS and not os.path.isfile(SWF_COMBINADO):
        faltas.append(SWF_COMBINADO)
    if destino in FONTE_DESTINOS and not os.listdir(LICENCAS_FONTES):
        faltas.append(LICENCAS_FONTES)
    pares = pares_do_pacote(destino)
    for par in pares:
        for nome in ("model.bin", "vocab.src.spm", "vocab.trg.spm", "manifest.json"):
            c = os.path.join(pasta_modelo(par), nome)
            if not os.path.isfile(c):
                faltas.append(c)
    if faltas:
        raise SystemExit("Faltam arquivos:\n  " + "\n  ".join(faltas))
    return pares



# Textos do instalador (FOMOD) na língua de cada pacote, pedido do autor. Os nomes das origens são
# endônimos (o nome de cada língua na própria língua), iguais em todos os pacotes.
ENDONIMO = {
    "de": "Deutsch", "es": "Español", "fr": "Français", "it": "Italiano", "ja": "日本語",
    "ko": "한국어", "pt": "Português", "ru": "Русский", "zh": "简体中文",
    "ar": "العربية", "ur": "اردو", "mr": "मराठी", "zh_hant": "繁體中文",
    "vi": "Tiếng Việt", "bn": "বাংলা", "hi": "हिन्दी", "id": "Bahasa Indonesia", "tr": "Türkçe",
    "is": "Íslenska", "en": "English", "pl": "Polski",
}
TEXTOS = {
    "en": {
        "alvo": "English", "modulo": "TranslationCore: English core", "groups": "Translation",
        "passo": "Source languages", "grupo": "Source languages",
        "desc": "Reads text written in {origem} and translates it into {alvo}. Untick it if no mod will use this language: less disk space; the download size does not change.",
    },
    "pl": {
        "alvo": "polski", "modulo": "TranslationCore: rdzeń polski", "groups": "Tłumaczenie",
        "passo": "Języki źródłowe", "grupo": "Języki źródłowe (angielski zawsze instalowany)",
        "desc": "Czyta tekst w języku {origem} i tłumaczy go na {alvo}. Odznacz, jeśli żaden mod nie użyje tego języka: zajmuje mniej miejsca na dysku; rozmiar pobierania się nie zmienia.",
    },
    "pt": {
        "alvo": "português", "modulo": "TranslationCore: núcleo português", "groups": "Tradução",
        "passo": "Idiomas de origem", "grupo": "Idiomas de origem (inglês sempre instalado)",
        "desc": "Lê textos escritos em {origem} e traduz para {alvo}. Desmarque se nenhum mod usar este idioma: ocupa menos espaço no disco; o tamanho do download não muda.",
    },
    "ru": {
        "alvo": "русский", "modulo": "TranslationCore: русское ядро", "groups": "Перевод",
        "passo": "Исходные языки", "grupo": "Исходные языки (английский устанавливается всегда)",
        "desc": "Читает текст на языке {origem} и переводит его на {alvo}. Снимите отметку, если ни один мод не будет использовать этот язык: займёт меньше места на диске; размер загрузки не меняется.",
    },
    "ja": {
        "alvo": "日本語", "modulo": "TranslationCore: 日本語コア", "groups": "翻訳",
        "passo": "元の言語", "grupo": "元の言語（英語は常にインストール）",
        "desc": "{origem}で書かれたテキストを読み、{alvo}に翻訳します。どのMODもこの言語を使わない場合はチェックを外してください: ディスク容量が減ります。ダウンロードサイズは変わりません。",
    },
    "zh": {
        "alvo": "简体中文", "modulo": "TranslationCore：简体中文核心", "groups": "翻译",
        "passo": "源语言", "grupo": "源语言（英语始终安装）",
        "desc": "读取{origem}文本并翻译成{alvo}。如果没有模组使用此语言，请取消勾选：磁盘占用会减少，下载大小不变。",
    },
    "ko": {
        "alvo": "한국어", "modulo": "TranslationCore: 한국어 코어", "groups": "번역",
        "passo": "원본 언어", "grupo": "원본 언어 (영어는 항상 설치됨)",
        "desc": "{origem}으로 쓰인 텍스트를 읽고 {alvo}로 번역합니다. 이 언어를 사용하는 모드가 없으면 선택을 해제하세요: 디스크 공간이 줄고, 다운로드 크기는 바뀌지 않습니다.",
    },
    "es": {
        "alvo": "español", "modulo": "TranslationCore: núcleo español", "groups": "Traducción",
        "passo": "Idiomas de origen", "grupo": "Idiomas de origen (el inglés siempre se instala)",
        "desc": "Lee textos escritos en {origem} y los traduce al {alvo}. Desmárquelo si ningún mod usará este idioma: ocupa menos espacio en disco; el tamaño de la descarga no cambia.",
    },
    "it": {
        "alvo": "italiano", "modulo": "TranslationCore: nucleo italiano", "groups": "Traduzione",
        "passo": "Lingue di origine", "grupo": "Lingue di origine (l'inglese è sempre installato)",
        "desc": "Legge i testi scritti in {origem} e li traduce in {alvo}. Deseleziona se nessun mod userà questa lingua: occupa meno spazio su disco; la dimensione del download non cambia.",
    },
    "de": {
        "alvo": "Deutsch", "modulo": "TranslationCore: deutscher Kern", "groups": "Übersetzung",
        "passo": "Ausgangssprachen", "grupo": "Ausgangssprachen (Englisch wird immer installiert)",
        "desc": "Liest Texte in {origem} und übersetzt sie nach {alvo}. Abwählen, wenn kein Mod diese Sprache verwendet: spart Speicherplatz auf der Festplatte; die Download-Größe ändert sich nicht.",
    },
    "fr": {
        "alvo": "français", "modulo": "TranslationCore : noyau français", "groups": "Traduction",
        "passo": "Langues source", "grupo": "Langues source (l'anglais est toujours installé)",
        "desc": "Lit les textes écrits en {origem} et les traduit en {alvo}. Décochez si aucun mod n'utilisera cette langue : cela libère de la place sur le disque ; la taille du téléchargement ne change pas.",
    },
    "ar": {
        "alvo": "العربية", "modulo": "TranslationCore: نواة العربية", "groups": "الترجمة",
        "passo": "لغات المصدر", "grupo": "لغات المصدر (الإنجليزية تُثبَّت دائمًا)",
        "desc": "يقرأ النصوص باللغة {origem} ويترجمها إلى {alvo}. ألغِ التحديد إذا لن يستخدم أي مود هذه اللغة: يصغر حجم القرص، ولا يتغير حجم التنزيل.",
    },
    "ur": {
        "alvo": "اردو", "modulo": "TranslationCore: اردو کور", "groups": "ترجمہ",
        "passo": "ماخذ زبانیں", "grupo": "ماخذ زبانیں (انگریزی ہمیشہ انسٹال ہوتی ہے)",
        "desc": "{origem} میں لکھے متن کو پڑھتا ہے اور اسے {alvo} میں ترجمہ کرتا ہے۔ اگر کوئی موڈ یہ زبان استعمال نہیں کرے گا تو نشان ہٹا دیں: ڈسک پر جگہ کم لگے گی، ڈاؤن لوڈ کا سائز نہیں بدلتا۔",
    },
    "mr": {
        "alvo": "मराठी", "modulo": "TranslationCore: मराठी कोर", "groups": "भाषांतर",
        "passo": "स्रोत भाषा", "grupo": "स्रोत भाषा (इंग्रजी नेहमी स्थापित होते)",
        "desc": "{origem} मधील मजकूर वाचतो आणि त्याचे {alvo} मध्ये भाषांतर करतो. कोणताही मोड ही भाषा वापरणार नसेल तर निवड काढा: डिस्कवर जागा कमी लागेल; डाउनलोडचा आकार बदलत नाही.",
    },
    "zh_hant": {
        "alvo": "繁體中文", "modulo": "TranslationCore：繁體中文核心", "groups": "翻譯",
        "passo": "來源語言", "grupo": "來源語言（英語一律安裝）",
        "desc": "讀取{origem}文字並翻譯成{alvo}。如果沒有模組會使用此語言，請取消勾選：硬碟占用會變小，下載大小不變。",
    },
    "hi": {
        "alvo": "हिन्दी", "modulo": "TranslationCore: हिन्दी कोर", "groups": "अनुवाद",
        "passo": "स्रोत भाषाएँ", "grupo": "स्रोत भाषाएँ (अंग्रेज़ी हमेशा इंस्टॉल होती है)",
        "desc": "{origem} में लिखा टेक्स्ट पढ़ता है और उसे {alvo} में अनुवाद करता है। अगर कोई मॉड यह भाषा इस्तेमाल नहीं करेगा तो चुनाव हटा दें: डिस्क पर जगह कम लगेगी; डाउनलोड का आकार नहीं बदलता।",
    },
    "bn": {
        "alvo": "বাংলা", "modulo": "TranslationCore: বাংলা কোর", "groups": "অনুবাদ",
        "passo": "উৎস ভাষা", "grupo": "উৎস ভাষা (ইংরেজি সবসময় ইনস্টল হয়)",
        "desc": "{origem} লেখা পড়ে এবং {alvo}-তে অনুবাদ করে। কোনো মড এই ভাষা ব্যবহার না করলে চিহ্ন তুলে দিন: ডিস্কে জায়গা কম লাগবে; ডাউনলোডের আকার বদলায় না।",
    },
    "vi": {
        "alvo": "Tiếng Việt", "modulo": "TranslationCore: lõi tiếng Việt", "groups": "Dịch",
        "passo": "Ngôn ngữ nguồn", "grupo": "Ngôn ngữ nguồn (luôn cài tiếng Anh)",
        "desc": "Đọc văn bản viết bằng {origem} và dịch sang {alvo}. Bỏ chọn nếu không mod nào dùng ngôn ngữ này: dung lượng ổ đĩa giảm; kích thước tải xuống không đổi.",
    },
    "is": {
        "alvo": "Íslenska", "modulo": "TranslationCore: íslenskur kjarni", "groups": "Þýðing",
        "passo": "Upprunamál", "grupo": "Upprunamál (enska er alltaf sett upp)",
        "desc": "Les texta á {origem} og þýðir hann yfir á {alvo}. Taktu hakið af ef enginn mod notar þetta tungumál: minna pláss á diski; stærð niðurhals breytist ekki.",
    },
}

# Fonte combinada (fonts_en.swf, Data\Interface): só para os destinos cujo alfabeto a fonte vanilla não tem.
FONTE_DESTINOS = {"ar", "ur", "mr", "hi", "bn", "vi", "zh_hant"}
SWF_COMBINADO = os.path.join(RAIZ, "fonts", "fonts_en.swf")
FONTE_TEXTOS = {
    "ar": ("خط الترجمة (fonts_en.swf)", "يضيف حروف اللغات المختارة إلى قوائم اللعبة. اختره إذا ظهرت مربعات بدلاً من الحروف."),
    "ur": ("ترجمہ کا فونٹ (fonts_en.swf)", "کھیل کے مینو میں منتخب زبانوں کے حروف شامل کرتا ہے۔ اگر حروف کی جگہ چوکور خانے نظر آئیں تو اسے منتخب کریں۔"),
    "mr": ("भाषांतर फॉन्ट (fonts_en.swf)", "निवडलेल्या भाषांची अक्षरे खेळाच्या मेनूमध्ये जोडते. अक्षरांऐवजी चौकोन दिसत असल्यास हा पर्याय निवडा."),
    "hi": ("अनुवाद फ़ॉन्ट (fonts_en.swf)", "चुनी गई भाषाओं के अक्षर गेम के मेनू में जोड़ता है। अगर अक्षरों की जगह चौकोर डिब्बे दिखें तो इसे चुनें।"),
    "bn": ("অনুবাদ ফন্ট (fonts_en.swf)", "নির্বাচিত ভাষার অক্ষর গেমের মেনুতে যুক্ত করে। অক্ষরের জায়গায় বাক্স দেখা গেলে এটি বেছে নিন।"),
    "vi": ("Phông chữ dịch (fonts_en.swf)", "Thêm chữ của các ngôn ngữ đã chọn vào menu trò chơi. Chọn nếu thấy ô vuông thay cho chữ."),
    "zh_hant": ("翻譯字型 (fonts_en.swf)", "把所選語言的字加入遊戲選單。如果文字顯示成方框，請選取此項。"),
}


def escreve_fomod(stage, destino, pares_origem, versao):
    pasta = os.path.join(stage, "fomod")
    os.makedirs(pasta, exist_ok=True)
    tx = TEXTOS[destino]
    alvo = tx["alvo"]
    # obrigatórios: só os pares do próprio destino (en-X e X-en); as origens são opcionais, mais abaixo
    obrigatorios = ([f"en-{destino}"] if destino != "en" else []) + ([f"{destino}-en"] if destino not in ("en", "pl") else [])
    pastas_obrigatorias = "".join(
        f'\t\t<folder source="{DEST_BASE}\\models\\{par}" destination="{DEST_BASE}\\models\\{par}"/>\n'
        for par in obrigatorios)
    info = f"""<?xml version="1.0" encoding="UTF-8"?>
<fomod>
\t<Name>{escape(tx["modulo"])}</Name>
\t<Author>94diogo</Author>
\t<Version>{escape(versao)}</Version>
\t<Groups>
\t\t<element>{escape(tx["groups"])}</element>
\t</Groups>
</fomod>
"""
    with io.open(os.path.join(pasta, "info.xml"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(info)

    def opcao(origem):
        par = f"{origem}-en"
        nome = ENDONIMO[origem]
        desc = tx["desc"].format(origem=nome, alvo=alvo)
        return (f'\t\t\t\t\t\t<plugin name="{escape(nome)} ({origem})">\n'
                f'\t\t\t\t\t\t\t<description>{escape(desc)}</description>\n'
                f'\t\t\t\t\t\t\t<files>\n'
                f'\t\t\t\t\t\t\t\t<folder source="{DEST_BASE}\\models\\{par}" destination="{DEST_BASE}\\models\\{par}" priority="0"/>\n'
                f'\t\t\t\t\t\t\t</files>\n'
                f'\t\t\t\t\t\t\t<typeDescriptor>\n'
                f'\t\t\t\t\t\t\t\t<type name="Recommended"/>\n'
                f'\t\t\t\t\t\t\t</typeDescriptor>\n'
                f'\t\t\t\t\t\t</plugin>\n')

    opcoes = "".join(opcao(o) for o in pares_origem)
    passo_fonte = ""
    if destino in FONTE_DESTINOS:
        nome_fonte, desc_fonte = FONTE_TEXTOS[destino]
        passo_fonte = (
            f'\t\t<installStep name="{escape(nome_fonte)}">\n'
            f'\t\t\t<optionalFileGroups order="Explicit">\n'
            f'\t\t\t\t<group name="{escape(nome_fonte)}" type="SelectAny">\n'
            f'\t\t\t\t\t<plugins order="Explicit">\n'
            f'\t\t\t\t\t\t<plugin name="{escape(nome_fonte)}">\n'
            f'\t\t\t\t\t\t\t<description>{escape(desc_fonte)}</description>\n'
            f'\t\t\t\t\t\t\t<files>\n'
            f'\t\t\t\t\t\t\t\t<file source="Interface\\fonts_en.swf" destination="Interface\\fonts_en.swf" priority="0"/>\n'
            f'\t\t\t\t\t\t\t</files>\n'
            f'\t\t\t\t\t\t\t<typeDescriptor>\n'
            f'\t\t\t\t\t\t\t\t<type name="Recommended"/>\n'
            f'\t\t\t\t\t\t\t</typeDescriptor>\n'
            f'\t\t\t\t\t\t</plugin>\n'
            f'\t\t\t\t\t</plugins>\n'
            f'\t\t\t\t</group>\n'
            f'\t\t\t</optionalFileGroups>\n'
            f'\t\t</installStep>\n'
        )
    modulo = f"""<?xml version="1.0" encoding="UTF-8"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://qconsulting.ca/fo3/ModConfig5.0.xsd">
\t<moduleName>{escape(tx["modulo"])}</moduleName>
\t<requiredInstallFiles>
\t\t<file source="{DEST_BASE}\\TranslationCore.dll" destination="{DEST_BASE}\\TranslationCore.dll"/>
\t\t<file source="{DEST_BASE}\\TranslationCore.ini" destination="{DEST_BASE}\\TranslationCore.ini"/>
\t\t<file source="{DEST_BASE}\\LICENSE.txt" destination="{DEST_BASE}\\LICENSE.txt"/>
\t\t<file source="{DEST_BASE}\\THIRD-PARTY.txt" destination="{DEST_BASE}\\THIRD-PARTY.txt"/>
\t\t<file source="{DEST_BASE}\\models\\SOURCES.md" destination="{DEST_BASE}\\models\\SOURCES.md"/>
{pastas_obrigatorias}
\t</requiredInstallFiles>
\t<installSteps order="Explicit">
\t\t<installStep name="{escape(tx["passo"])}">
\t\t\t<optionalFileGroups order="Explicit">
\t\t\t\t<group name="{escape(tx["grupo"])}" type="SelectAny">
\t\t\t\t\t<plugins order="Explicit">
{opcoes}\t\t\t\t\t</plugins>
\t\t\t\t</group>
\t\t\t</optionalFileGroups>
\t\t</installStep>
{passo_fonte}\t</installSteps>
</config>
"""
    with io.open(os.path.join(pasta, "ModuleConfig.xml"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(modulo)

def escreve_sources(caminho, pares):
    """SOURCES.md do pacote: uma linha por par, com origem, variante, data do registro e SHA-256 do model.bin.
    Vem do manifest.json de cada pasta (registro da Mozilla, licença MPL-2.0)."""
    linhas = [
        "# Translation models",
        "",
        "Models from Mozilla Firefox Translations (https://github.com/mozilla/translations). "
        "Licence: Mozilla Public License 2.0 (https://www.mozilla.org/MPL/2.0/). "
        "The files are the same as in the registry, only unpacked.",
        "",
        "| Pair | Variant | Registry (date) | model.bin SHA-256 |",
        "| --- | --- | --- | --- |",
    ]
    for par in pares:
        with open(os.path.join(pasta_modelo(par), "manifest.json"), encoding="utf-8") as f:
            m = json.load(f)
        linhas.append(f"| {par} | {m['architecture']} ({m['releaseStatus']}) | "
                      f"{m['registryDate']} | {m['files']['model.bin']['sha256']} |")
    with io.open(caminho, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(linhas) + "\n")


def monta(destino, saida, versao):
    pares = conferir_entradas(destino)
    origens = origens_para(destino)
    stage = os.path.join(saida, f"stage-{destino}")
    if os.path.isdir(stage):
        shutil.rmtree(stage)
    os.makedirs(os.path.join(stage, "SKSE", "Plugins", "TranslationCore", "models"))
    base = os.path.join(stage, "SKSE", "Plugins", "TranslationCore")
    shutil.copyfile(DLL, os.path.join(base, "TranslationCore.dll"))
    # a licença fica dentro da pasta do núcleo; os caminhos do FOMOD são relativos à raiz do zip
    shutil.copyfile(LICENCA, os.path.join(base, "LICENSE.txt"))
    # avisos das bibliotecas embutidas na DLL (bergamot, Marian, intgemm, SentencePiece, PCRE2... MIT, BSD, MPL)
    shutil.copyfile(AVISOS, os.path.join(base, "THIRD-PARTY.txt"))
    # licença SIL OFL das fontes (fonts_en.swf combinado): o texto acompanha a fonte
    os.makedirs(os.path.join(base, "licenses-fontes"), exist_ok=True)
    for nome in sorted(os.listdir(LICENCAS_FONTES)):
        shutil.copyfile(os.path.join(LICENCAS_FONTES, nome), os.path.join(base, "licenses-fontes", nome))
    for par in pares:
        shutil.copytree(pasta_modelo(par), os.path.join(base, "models", par), ignore=shutil.ignore_patterns("lex.bin"))
    if destino in FONTE_DESTINOS:
        # a fonte vai para Data\Interface (fora da pasta do núcleo); o FOMOD a instala como opção
        os.makedirs(os.path.join(stage, "Interface"), exist_ok=True)
        shutil.copyfile(SWF_COMBINADO, os.path.join(stage, "Interface", "fonts_en.swf"))
    escreve_sources(os.path.join(base, "models", "SOURCES.md"), pares)
    # idioma da instalação: o núcleo lê daqui (API v2, InstallLanguage); CRLF como os outros .ini do jogo
    with open(os.path.join(base, "TranslationCore.ini"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(f"[General]\nLanguage={TOKEN_IDIOMA[destino]}\n")
    escreve_fomod(stage, destino, origens, versao)
    return stage, pares, origens


def zipa(stage, caminho_zip):
    if os.path.isfile(caminho_zip):
        os.remove(caminho_zip)
    with zipfile.ZipFile(caminho_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for raiz, _, arquivos in os.walk(stage):
            for nome in sorted(arquivos):
                completo = os.path.join(raiz, nome)
                z.write(completo, os.path.relpath(completo, stage).replace(os.sep, "/"))
    return caminho_zip


def main(argv):
    # antes de apagar qualquer pasta: os avisos têm que existir (sem eles o zip sairia sem licença)
    for necessario in (DLL, LICENCA, AVISOS):
        if not os.path.isfile(necessario):
            raise SystemExit(f"arquivo obrigatório ausente: {necessario}")
    ap = argparse.ArgumentParser()
    ap.add_argument("destino")
    ap.add_argument("--saida", required=True)
    ap.add_argument("--versao", default="0.1.0")
    a = ap.parse_args(argv)
    if a.destino not in NOME_DESTINO:
        raise SystemExit(f"destino inválido: {a.destino}")
    if a.destino not in TOKEN_IDIOMA:
        raise SystemExit(f"destino sem token de idioma no MAT (TranslationCore.ini): {a.destino}")
    os.makedirs(a.saida, exist_ok=True)
    stage, pares, origens = monta(a.destino, a.saida, a.versao)
    zip_path = os.path.join(a.saida, f"TranslationCore-{a.destino}-{a.versao}.zip")
    zipa(stage, zip_path)
    print(f"destino {a.destino}: {len(pares)} pares ({len(origens)} origens opcionais)")
    print("zip:", zip_path, os.path.getsize(zip_path), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
