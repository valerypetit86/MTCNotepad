from PyQt6.QtGui import QColor, QFont
from PyQt6.Qsci import QsciLexerCustom

class MTCLexer(QsciLexerCustom):
    """
    Lexer personnalisé pour la coloration syntaxique des fichiers MTC dans QScintilla.
    Cible : Commentaires, Déclarations de variables et Symboles (& # \\ + - * / = < > ( ) [ ]).
    QScintilla compte en OCTETS : le texte est donc analysé octet par octet
    (un caractère accentué en UTF-8 occupe 2 octets).
    """
    # Définition des styles (indices uniques)
    STYLE_DEFAULT = 0
    STYLE_COMMENT = 1
    STYLE_DECLARATION = 2
    STYLE_SYMBOL = 3
    STYLE_EXEC = 4          # /' TITRE et /'' : groupes du menu de l'exec (lus par l'automate)

    # Attributs de police par style : (gras, italique)
    STYLE_FONT_ATTRS = {
        STYLE_DEFAULT: (False, False),
        STYLE_COMMENT: (False, True),
        STYLE_DECLARATION: (True, False),
        STYLE_SYMBOL: (True, False),
        STYLE_EXEC: (True, False),
    }

    OPERATORS = "&#\\+-*/=<>()[]"   # ET, OU, NON, calculs, comparaisons, groupes
    KEYWORDS = ("DECLARATIONS", "INITIALIZATION", "INITIALISATION")

    PAPER_COLOR = "#FFFFFF"   # fond clair par défaut (modifiable via apply_paper)

    def __init__(self, parent=None, font_family="Consolas", font_size=10):
        super().__init__(parent)
        
        # Couleurs fixes (thème clair)
        self.setColor(QColor("#333333"), self.STYLE_DEFAULT)
        self.setColor(QColor("#008000"), self.STYLE_COMMENT)
        self.setColor(QColor("#000080"), self.STYLE_DECLARATION)
        self.setColor(QColor("#A52A2A"), self.STYLE_SYMBOL)
        self.setColor(QColor("#B35C00"), self.STYLE_EXEC)
        self.setDefaultColor(QColor("#333333"))

        # Fond
        self.apply_paper(QColor(self.PAPER_COLOR))

        # Polices (famille et taille modifiables)
        self.apply_font(font_family, font_size)

    def apply_paper(self, color):
        """Applique la couleur de fond à tous les styles."""
        self.setDefaultPaper(color)
        for style in self.STYLE_FONT_ATTRS:
            self.setPaper(color, style)

    def apply_font(self, family, size):
        """Applique la police et la taille à tous les styles (conserve gras/italique)."""
        self.font_family = family
        self.font_size = size

        base = QFont(family)
        base.setPointSize(size)
        self.setDefaultFont(base)

        for style, (bold, italic) in self.STYLE_FONT_ATTRS.items():
            font = QFont(family)
            font.setPointSize(size)
            font.setBold(bold)
            font.setItalic(italic)
            self.setFont(font, style)

    def languageName(self):
        return "MTC"

    def description(self, style):
        if style == self.STYLE_COMMENT:
            return "Comment"
        elif style == self.STYLE_DECLARATION:
            return "Declaration"
        elif style == self.STYLE_SYMBOL:
            return "Symbol"
        elif style == self.STYLE_EXEC:
            return "Exec group"
        return "Default"

    @staticmethod
    def _get_bytes(editor, start, end):
        """Octets du document entre start et end (positions Scintilla)."""
        try:
            return bytes(editor.bytes(start, end))
        except (AttributeError, TypeError):
            return editor.text().encode('utf-8')[start:end]

    @staticmethod
    def _is_ident_char(c):
        return c.isascii() and (c.isalnum() or c == '_')

    @staticmethod
    def _at_line_start(text, i):
        """True si seuls des espaces / tabulations précèdent text[i] sur sa ligne."""
        j = i - 1
        while j >= 0 and text[j] in ' \t':
            j -= 1
        return j < 0 or text[j] in '\r\n'

    def styleText(self, start, end):
        """
        Applique les styles sur la plage [start, end[ exprimée en octets.
        Chaque octet est converti en un caractère (latin-1) : les longueurs
        passées à setStyling() sont donc exactement des nombres d'octets.
        """
        editor = self.editor()
        if editor is None or end <= start:
            return

        text = self._get_bytes(editor, start, end).decode('latin-1')
        length = len(text)

        self.startStyling(start)
        i = 0
        # tabulations déjà passées sur la ligne de départ (la plage peut commencer en milieu de ligne)
        tabs = 0
        if start > 0:
            before = self._get_bytes(editor, max(0, start - 400), start).decode('latin-1')
            tabs = before[before.rfind('\n') + 1:].count('\t')

        while i < length:
            char = text[i]

            if char == '\n':
                tabs = 0
            elif char == '\t':
                tabs += 1
                if tabs == 2:
                    # « condition <tab> action <tab> commentaire » : après la 2e tabulation, un commentaire
                    line_end = text.find('\n', i)
                    if line_end == -1:
                        line_end = length
                    self.setStyling(line_end - i, self.STYLE_COMMENT)
                    i = line_end
                    continue

            # 1. Commentaires : '/' en premier caractère non blanc de la ligne (ailleurs : division)
            if char == '/' and self._at_line_start(text, i):
                line_end = text.find('\n', i)
                if line_end == -1:
                    line_end = length
                exec_group = i + 1 < length and text[i + 1] == "'"
                self.setStyling(line_end - i, self.STYLE_EXEC if exec_group else self.STYLE_COMMENT)
                i = line_end
                continue

            # 2. Symboles de calcul et opérateurs : & + - ( ) / < >
            if char in self.OPERATORS:
                self.setStyling(1, self.STYLE_SYMBOL)
                i += 1
                continue

            # 3. Mots : variables (lettres + chiffres : SQ1, R100, 1T4, 32/BI/00...)
            if self._is_ident_char(char):
                word_start = i
                while i < length and (self._is_ident_char(text[i]) or text[i] == '/'):
                    i += 1
                # « SA1:0 » : position d'un commutateur, le nom se poursuit après le « : »
                if i + 1 < length and text[i] == ':' and text[i + 1] in '0123456789':
                    i += 1
                    while i < length and text[i] in '0123456789':
                        i += 1
                word = text[word_start:i]

                has_digit = any(c.isdigit() for c in word)
                has_alpha = any(c.isalpha() for c in word)
                if (has_digit and has_alpha) or word in self.KEYWORDS:
                    self.setStyling(len(word), self.STYLE_DECLARATION)
                else:
                    self.setStyling(len(word), self.STYLE_DEFAULT)
                continue

            # Par défaut (espaces, octets non ASCII, autres) : 1 octet
            self.setStyling(1, self.STYLE_DEFAULT)
            i += 1