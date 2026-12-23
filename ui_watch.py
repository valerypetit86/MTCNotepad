"""Surveillance de variables : un double-clic sur une variable la colore partout (10 variables, 10 couleurs)."""
from ui_common import *
from replace_core import build_regex, find_matches, line_starts, offset_to_line_index

MAX_WATCH = len(IND_WATCH)
RE_WATCH_WORD = re.compile(r"^[A-Za-z][A-Za-z0-9_$]*(?::\d+)?$")


class WatchMixin:
    def init_watch(self):
        self.watch_words = []                     # mots surveillés, du plus ancien au plus récent (10 au maximum)
        self.watch_slot = {}                      # mot -> numéro de couleur (stable tant que le mot est surveillé)
        self.watch_timer = QTimer(self)
        self.watch_timer.setSingleShot(True)
        self.watch_timer.setInterval(400)
        self.watch_timer.timeout.connect(self.refresh_watch)

    def schedule_watch(self):
        if self.watch_words:
            self.watch_timer.start()

    def toggle_watch(self, word):
        """Ajoute ou retire une variable de la surveillance (menu contextuel)."""
        key = word.upper()
        if not RE_WATCH_WORD.match(key):
            return
        if key in self.watch_words:
            self.watch_words.remove(key)
            self.watch_slot.pop(key, None)
        else:
            if len(self.watch_words) >= MAX_WATCH:
                self.watch_slot.pop(self.watch_words.pop(0), None)
            free = [i for i in range(MAX_WATCH) if i not in self.watch_slot.values()]
            self.watch_slot[key] = free[0]
            self.watch_words.append(key)
        self.refresh_watch()

    def on_editor_double_click(self, editor, position, modifiers):
        """Double-clic : surveille la variable sous le curseur ; un second double-clic sur elle l'enlève.
        Au-delà de 3 variables, la plus ancienne est remplacée."""
        if not getattr(self, "watch_dblclick", True):
            return
        if position < 0 or modifiers & 3:                 # Maj ou Ctrl enfoncé (bits Scintilla) : on ne surveille pas
            return
        line, index = editor.lineIndexFromPosition(position)
        word = editor.get_word_at_index(editor.text(line), index)
        if not word or not RE_WATCH_WORD.match(word):
            return
        key = word.upper()
        if key in self.watch_words:
            self.watch_words.remove(key)
            self.watch_slot.pop(key, None)
        else:
            if len(self.watch_words) >= MAX_WATCH:
                self.watch_slot.pop(self.watch_words.pop(0), None)
            free = [i for i in range(MAX_WATCH) if i not in self.watch_slot.values()]
            self.watch_slot[key] = free[0]
            self.watch_words.append(key)
        self.refresh_watch()

    def clear_watch(self, _checked=False):
        self.watch_words = []
        self.watch_slot = {}
        self.refresh_watch()

    def watch_slots(self):
        """Couleur de chaque mot : fixe tant que le mot est surveillé."""
        return [(self.watch_slot.get(w, i), w) for i, w in enumerate(self.watch_words)]

    def refresh_watch(self):
        """Recolore tous les éditeurs (3 onglets du code en cours et volet Original) ; 1.17.4 : repère aussi, dans
        la minimap, les lignes où se trouve chaque variable surveillée (couleur de la plus récente si plusieurs)."""
        self.watch_timer.stop()
        bottoms = list(getattr(self, "editors_bottom", []))
        for n, editor in enumerate(list(self.editors_top) + list(self.original_editors)):
            lines_color = {}
            size = editor.SendScintilla(QsciScintilla.SCI_GETLENGTH)
            for ind in IND_WATCH:
                editor.SendScintilla(QsciScintilla.SCI_SETINDICATORCURRENT, ind)
                editor.SendScintilla(QsciScintilla.SCI_INDICATORCLEARRANGE, 0, size)
            if not self.watch_words:
                self._set_watch_minimap(editor, bottoms, n, lines_color)
                continue
            text = editor.text()
            starts = line_starts(text)
            for slot, word in self.watch_slots():
                regex = build_regex(word, False, True)
                editor.SendScintilla(QsciScintilla.SCI_SETINDICATORCURRENT, IND_WATCH[slot])
                for start, end in find_matches(text, regex):
                    l1, i1 = offset_to_line_index(starts, start)
                    l2, i2 = offset_to_line_index(starts, end)
                    p1 = editor.positionFromLineIndex(l1, i1)
                    p2 = editor.positionFromLineIndex(l2, i2)
                    editor.SendScintilla(QsciScintilla.SCI_INDICATORFILLRANGE, p1, p2 - p1)
                    lines_color[l1] = WATCH_COLORS[slot]     # du plus ancien au plus récent : le dernier l'emporte
            self._set_watch_minimap(editor, bottoms, n, lines_color)
        self.update_watch_label()

    def _set_watch_minimap(self, editor, bottoms, n, lines_color):
        """Repères de surveillance dans la minimap de l'éditeur (et de son volet bas, même onglet)."""
        for ed in (editor, bottoms[n] if n < len(self.editors_top) and n < len(bottoms) else None):
            if ed is not None and getattr(ed, "minimap", None) is not None:
                ed.minimap.set_watch_marks(lines_color)

    def update_watch_label(self):
        if hasattr(self, "action_clear_watch"):
            self.action_clear_watch.setEnabled(bool(self.watch_words))
        if not hasattr(self, "btn_watch"):
            return
        self.btn_watch.setVisible(bool(self.watch_words))
        if self.watch_words:
            chips = "  ".join(f"●{w}" for w in self.watch_words)
            self.btn_watch.setText(tr("watch.label", words=chips))
            colors = [WATCH_COLORS[i] for i, _w in self.watch_slots()]
            self.btn_watch.setStyleSheet("QPushButton { border: none; padding: 0 6px; border-bottom: 3px solid %s; }"
                                         % colors[-1])
