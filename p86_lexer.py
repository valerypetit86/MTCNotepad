"""Coloration des sources PL/M-86 (.P86), dans l'esprit de celle des fichiers .MTC (mtc_lexer.py)."""
from PyQt6.QtGui import QColor, QFont
from PyQt6.Qsci import QsciLexerCustom

import plm_model as pm


class P86Lexer(QsciLexerCustom):
    STYLE_DEFAULT, STYLE_COMMENT, STYLE_KEYWORD, STYLE_STRING, STYLE_NUMBER, STYLE_DIRECTIVE, \
        STYLE_OPERATOR, STYLE_GEM, STYLE_MTC, STYLE_PROC = range(10)

    STYLES = {
        # style : (couleur, gras, italique)
        STYLE_DEFAULT: ("#333333", False, False),
        STYLE_COMMENT: ("#008000", False, True),      # comme les commentaires MTC
        STYLE_KEYWORD: ("#1F3A93", True, False),
        STYLE_STRING: ("#A31515", False, False),
        STYLE_NUMBER: ("#098658", False, False),
        STYLE_DIRECTIVE: ("#7F7F7F", False, True),
        STYLE_OPERATOR: ("#A52A2A", True, False),     # comme les symboles MTC
        STYLE_GEM: ("#8E24AA", False, False),         # constantes TYP$..., BCK$..., FOR$...
        STYLE_MTC: ("#000080", True, False),          # REG / LF / EF : variables MTC (comme les déclarations)
        STYLE_PROC: ("#B35C00", True, False),         # routines
    }
    PAPER_COLOR = "#FFFFFF"

    def __init__(self, parent=None, font_family="Consolas", font_size=10):
        super().__init__(parent)
        self.procs = set()
        for style, (color, _b, _i) in self.STYLES.items():
            self.setColor(QColor(color), style)
        self.setDefaultColor(QColor(self.STYLES[self.STYLE_DEFAULT][0]))
        self.apply_paper(QColor(self.PAPER_COLOR))
        self.apply_font(font_family, font_size)

    def apply_paper(self, color):
        self.setDefaultPaper(color)
        for style in self.STYLES:
            self.setPaper(color, style)

    def apply_font(self, family, size):
        base = QFont(family)
        base.setPointSize(size)
        self.setDefaultFont(base)
        for style, (_c, bold, italic) in self.STYLES.items():
            f = QFont(family)
            f.setPointSize(size)
            f.setBold(bold)
            f.setItalic(italic)
            self.setFont(f, style)

    def language(self):
        return "PL/M-86"

    def description(self, style):
        return {self.STYLE_COMMENT: "Comment", self.STYLE_KEYWORD: "Keyword", self.STYLE_STRING: "String",
                self.STYLE_NUMBER: "Number", self.STYLE_DIRECTIVE: "Directive", self.STYLE_OPERATOR: "Operator",
                self.STYLE_GEM: "GEM constant", self.STYLE_MTC: "MTC variable",
                self.STYLE_PROC: "Procedure"}.get(style, "Default")

    def styleText(self, start, end):
        """Le fichier est recoloré en entier (les commentaires /* */ couvrent plusieurs lignes ; les sources
        PL/M font quelques dizaines de Ko). Les positions Scintilla sont en octets : le texte est lu en octets
        puis décodé en latin-1 (un caractère = un octet)."""
        editor = self.editor()
        if editor is None:
            return
        try:
            data = bytes(editor.bytes(0, editor.length()))
        except (AttributeError, TypeError):
            data = editor.text().encode("utf-8")
        text = data.decode("latin-1")
        self.startStyling(0)
        for kind, a, b, tok in pm.tokenize(text):
            style = self.STYLE_DEFAULT
            if kind == pm.TK_COMMENT:
                style = self.STYLE_COMMENT
            elif kind == pm.TK_STRING:
                style = self.STYLE_STRING
            elif kind == pm.TK_NUMBER:
                style = self.STYLE_NUMBER
            elif kind == pm.TK_DIRECTIVE:
                style = self.STYLE_DIRECTIVE
            elif kind == pm.TK_OP:
                style = self.STYLE_OPERATOR if tok not in ",;." else self.STYLE_DEFAULT
            elif kind == pm.TK_WORD:
                up = tok.upper()
                n = pm.norm(tok)
                if up in pm.KEYWORDS or up in ("LITERALLY",):
                    style = self.STYLE_KEYWORD
                elif up in pm.MTC_ARRAYS or up == "SMTCL":
                    style = self.STYLE_MTC
                elif n in pm.BUILTIN_LIT or "$" in tok and tok.split("$")[0].upper() in (
                        "TYP", "BCK", "FOR", "ASC", "DECIMAL", "VAL"):
                    style = self.STYLE_GEM
                elif n in self.procs:
                    style = self.STYLE_PROC
            self.setStyling(b - a, style)
