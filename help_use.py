"""
Aide « Utiliser MTC Notepad » (1.8.0) : pages regroupées par thème, avec sous-titres et captures recadrées.

USE_FR / USE_EN : [(clé du groupe, [(ancre, titre, html), ...]), ...]. Les titres des groupes sont dans
help_texts._UI ; le groupe "compile" reçoit les pages de help_compile.py. Les repères <!--img:nom--> placent les
captures (help_images/<langue>/<nom>.png, créées par make_help_images.py) ; une capture absente est ignorée.
"""

_T = '<table border="1" cellspacing="0" cellpadding="4" width="100%">'
_NOTE = '<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td>{}</td></tr></table>'

# ======================================================================================================== FR
_START_FR = [
    ("intro", "Présentation", r"""
<p>MTC Notepad sert à <b>lire</b>, <b>modifier</b> et <b>compiler</b> les programmes des automates <b>MTC</b>
(fichiers <code>.mtc</code>) des séries 80, 86 et 90.</p>
<p><b>But :</b> intervenir sur un programme existant sans le dégrader. Le fichier d'origine est respecté : encodage, fins de
ligne et caractères sont conservés.</p>
<p><b>Sécurité :</b> le fichier n'est modifié que si vous passez en <b>mode Édition</b>, puis enregistrez. L'enregistrement
passe par un fichier temporaire, relu avant de remplacer l'original.</p>
<!--img:main_window-->
<h3>1) La fenêtre</h3>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Zone</th><th>Rôle</th><th>Voir</th></tr>
<tr><td>Menus</td><td>Fichier, Édition, Affichage, Outils, À propos</td><td><a href="#keys">Raccourcis</a></td></tr>
<tr><td>Barre d'outils</td><td>Mode Édition, repères, grafcets, tables, comparaison</td>
<td><a href="#toolbar">La barre d'outils</a></td></tr>
<tr><td>Onglets</td><td>Historique, Déclarations, Programme</td><td><a href="#tabs">Les trois onglets</a></td></tr>
<tr><td>Éditeur et minimap</td><td>Le code en couleur. À droite : l'aperçu de tout l'onglet, lignes modifiées en vert</td>
<td><a href="#view">Affichage</a></td></tr>
<tr><td>Barre d'état</td><td>Position, EPROM, R255, problèmes, surveillance, mode</td>
<td><a href="#r255">La barre d'état et R255</a></td></tr>
</table>
<h3>2) Les étapes d'une intervention</h3>
<ol>
<li><b>Ouvrir</b> le programme : Ctrl+O, puis le numéro de projet — <a href="#open">Ouvrir un fichier</a>.</li>
<li><b>Analyser</b> : <a href="#search">recherche</a>, <a href="#mnemonics">table des mnémoniques</a>,
<a href="#grafcets">grafcets</a>, <a href="#outline">plan du programme</a>.</li>
<li><b>Modifier</b> : <a href="#edit">mode Édition</a> (Ctrl+E), modification, mise à jour de R255, enregistrement
(Ctrl+S).</li>
<li><b>Contrôler</b> : <a href="#check">vérification du code</a>, <a href="#compare">comparaison</a> avec l'original,
<a href="#report">fiche de tests</a>.</li>
<li><b>Compiler</b> pour obtenir le fichier .HEX (menu Outils, Ctrl+F9) — <a href="#compile">Compiler un programme</a>.</li>
</ol>
<p>Pour comprendre l'automate lui-même, voir le chapitre <a href="#mtc-principe">Comprendre le MTC</a>.</p>
"""),
    ("toolbar", "La barre d'outils", r"""
<p>Les boutons sont groupés par usage. Le survol d'un bouton affiche son nom et son raccourci. L'option <b>texte sous
les icônes</b> (<a href="#settings">Paramètres &gt; Affichage</a>) ajoute un libellé court.</p>
<!--img:toolbar-->
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Bouton</th><th>Rôle</th><th>Raccourci</th></tr>
<tr><td>Édition (crayon)</td><td>Passe du mode Visualisation (lecture seule) au mode Édition —
<a href="#edit">Modifier et enregistrer</a></td><td>Ctrl+E</td></tr>
<tr><td>Annuler / Rétablir</td><td>Annule ou rétablit la dernière modification</td><td>Ctrl+Z / Ctrl+Y</td></tr>
<tr><td>Déclar. (<b>D</b>)</td><td>Insère le repère DECLARATIONS — <a href="#markers">Repères</a></td><td></td></tr>
<tr><td>Titre R / Sous-titre r</td><td>Insère un repère de plan — <a href="#markers">Repères</a></td>
<td>Ctrl+Maj+B / Ctrl+Alt+B</td></tr>
<tr><td>Grafcets</td><td><a href="#grafcets">Grafcets</a> des séquences</td><td>F9</td></tr>
<tr><td>Mnémo.</td><td><a href="#mnemonics">Table des mnémoniques</a></td><td>Ctrl+Maj+M</td></tr>
<tr><td>Relevé</td><td><a href="#readings">Relevé des valeurs SA / R</a></td><td>Ctrl+Maj+R</td></tr>
<tr><td>Notes</td><td><a href="#notes">Bloc-notes du MTC</a></td><td></td></tr>
<tr><td>Schémas</td><td>Ouvre le dossier des schémas électriques du MTC (dossier réglé dans les
<a href="#settings">Paramètres</a>)</td><td></td></tr>
<tr><td>Scinder</td><td>Deux vues du même onglet — <a href="#view">Affichage</a></td><td></td></tr>
<tr><td>Comparer</td><td>Affiche la version du disque à côté — <a href="#compare">Comparer</a></td><td></td></tr>
<tr><td>Rapport</td><td><a href="#report">Fiche de tests</a> (visible quand une modification est en cours)</td><td></td></tr>
<tr><td>Exec</td><td><a href="#execmenu">Écrans de l'exec</a> (visible quand un programme est ouvert)</td><td></td></tr>
<tr><td>GEM</td><td><a href="#compile-p86">Éditeur PL/M</a> (visible si le dossier contient des .P86)</td><td></td></tr>
<tr><td>Signet ◀ / ▶</td><td>Signet précédent / suivant (visibles dès qu'un signet est posé) —
<a href="#context">Signets</a></td><td>Maj+F2 / F2</td></tr>
<tr><td>Dossier orange</td><td>Envoyer vers V30_root (selon le cas) — <a href="#open">Ouvrir</a></td><td></td></tr>
<tr><td>Dossier bleu (à droite)</td><td>Ouvre <code>C:\V30_root</code> dans l'explorateur — <a href="#open">Ouvrir</a></td>
<td></td></tr>
</table>
<p>La compilation et les outils (injection MTC90, aperçu des menus…) sont dans le menu <b>Outils</b> —
<a href="#compile">Compiler un programme</a>.</p>
"""),
    ("open", "Ouvrir un fichier", r"""
<h3>1) Ouvrir par numéro de projet</h3>
<p><b>Fichier &gt; Ouvrir…</b> (Ctrl+O) demande d'abord un <b>numéro de projet</b>.</p>
<p>Pendant le chargement d'un programme, une <b>barre de chargement</b> en bas à gauche indique l'étape en cours
(lecture, onglets, version de référence).</p>
<p>Au démarrage du logiciel, le logo (celui affiché au centre quand aucun programme n'est ouvert) et le numéro de
version s'affichent pendant le chargement ; la fenêtre apparaît ensuite en fondu.</p>
<p><b>Exemple :</b> saisie <code>415</code> → recherche du dossier <code>MTC415</code> dans les dossiers réseau définis dans
<a href="#settings">Paramètres &gt; Fichiers</a> (par défaut <code>MTC80</code>, <code>MTC86</code> et <code>MTC90</code>),
puis ouverture de <code>MTC415.mtc</code>.</p>
<p>Le bouton <b>Choisir…</b> ouvre la sélection de fichier habituelle. Cette fenêtre de saisie peut être désactivée dans
les paramètres.</p>
<!--img:open-->
<h3>2) Les autres façons d'ouvrir</h3>
<ul>
<li><b>Glisser-déposer</b> un fichier sur la fenêtre.</li>
<li>Bouton <b>V30_root</b> (dossier bleu, à droite de la barre d'outils) : ouvre <code>C:\V30_root</code> dans
l'explorateur.</li>
<li><b>Fichier &gt; Fichiers récents</b> : les 10 derniers fichiers ouverts. Le survol d'une entrée affiche son chemin
complet.</li>
<li><b>Double-clic dans l'explorateur Windows</b> : activer <a href="#settings">Paramètres &gt; Fichiers</a> &gt;
<b>Associer les fichiers .mtc à MTC Notepad</b>. L'association est faite pour la session de l'utilisateur, sans droits
d'administrateur. <b>Dissocier</b> la retire.</li>
<li><b>Espace de travail</b> (panneau de gauche) : arborescence des dossiers et
<a href="#workspace">fichiers du projet</a>.</li>
</ul>
<h3>3) Plusieurs fichiers, fermeture</h3>
<ul>
<li><b>Fichier &gt; Ouvrir dans une nouvelle fenêtre…</b> : un second programme dans une autre fenêtre, pour comparer ou
copier de l'un à l'autre. Chaque fenêtre a sa propre copie de secours.</li>
<li><b>Fichier &gt; Fermer</b> (Ctrl+W), ou la croix au coin des onglets : ferme le fichier sans quitter l'application.
Les modifications non enregistrées sont proposées à l'enregistrement.</li>
</ul>
<p><b>Fichier du réseau</b> (lecteur J:, chemin <code>\\serveur\…</code>) : il est en <b>lecture seule</b>. Pour le
modifier, copiez-le sur C: ou sur une clé USB.</p>
<h3>4) Envoyer vers V30_root</h3>
<p><b>But :</b> placer le programme dans le dossier de compilation.</p>
<p>Le bouton orange <b>Envoyer vers V30_root</b> apparaît si les trois conditions suivantes sont réunies :</p>
<ul>
<li>un dossier au nom du projet existe dans <code>C:\V30_root\mtc80|mtc86|mtc90\appli</code> ;</li>
<li>le programme n'a pas été ouvert depuis ce dossier ;</li>
<li>le programme ouvert est identique à la version du disque (enregistré).</li>
</ul>
<p>Après confirmation (les dates des deux fichiers sont affichées), le <code>.mtc</code> du dossier V30_root est remplacé
par le programme ouvert. Il est alors prêt à être <a href="#compile">compilé</a>.</p>
"""),
    ("workspace", "Espace de travail et fichiers du projet", r"""
<p>Un dossier de programme contient plus que le <code>.MTC</code> : écrans GEM, routines, scripts de compilation,
listings, notes… L'<b>espace de travail</b> (panneau de gauche) les présente.</p>
<p>Il s'affiche à l'ouverture d'un programme. La croix du panneau le masque jusqu'au programme suivant. Sans programme
ouvert, il propose le bouton <b>Ouvrir un programme…</b>.</p>
<h3>1) Les deux parties du panneau</h3>
<ul>
<li><b>Partie haute</b> : l'arborescence des dossiers, limitée aux programmes <code>.MTC</code>. Un double-clic ouvre
un autre programme.</li>
<li><b>Partie basse</b> : les <b>fichiers du projet</b> (dossier du programme ouvert), rangés par rôle. Le programme
ouvert est en gras. La date de dernière modification est à droite. Le bouton ⟳ actualise la liste, par exemple après
une compilation.</li>
<li><b>Clic droit</b> : ouvre le dossier dans l'explorateur, ou y sélectionne le fichier cliqué.</li>
</ul>
<!--img:workspace-->
<h3>2) Les rubriques</h3>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Rubrique</th><th>Fichiers</th><th>Double-clic</th></tr>
<tr><td>Écrans et routines PL/M</td><td><code>.P86</code> (écrans GEM), <code>.PLM</code>, <code>.LIT</code>,
<code>.USR</code>, et <code>.MAN</code> : code MTC qui relie le clavier / le pupitre GEM au programme pour les actions en
manuel (généré avec les pupitres)</td>
<td><a href="#compile-p86">éditeur PL/M</a> ; <code>.MAN</code> : visionneuse avec coloration MTC et infobulles des
variables du programme ouvert</td></tr>
<tr><td>Sources assembleur</td><td><code>.ASM</code>, <code>.SRC</code> (exemple : PROM de messages MESxx)</td>
<td>visionneuse</td></tr>
<tr><td>Scripts de compilation</td><td><code>.CSD</code>, <code>.CS</code>, <code>.BAT</code>…</td><td>visionneuse</td></tr>
<tr><td>Résultats de compilation</td><td><code>.HEX</code>, <code>.MAP</code>, listings</td><td>visionneuse</td></tr>
<tr><td>Notes et documentation</td><td><code>.TXT</code>, <code>.DOC</code>, <code>LISEZ.MOI</code>…</td>
<td>visionneuse</td></tr>
<tr><td>Autres fichiers texte</td><td>fichiers dont le rôle n'est pas reconnu</td><td>visionneuse</td></tr>
<tr><td>Sauvegardes</td><td><code>.bak</code> (rubrique repliée)</td><td>visionneuse</td></tr>
</table>
<p>Les <b>fichiers binaires</b> (outils Intel, objets, exécutifs, tables d'exec, tableurs) ne sont pas listés : leur nombre
est indiqué sous la liste.</p>
<p><b>Attention :</b> le classement se fait sur l'extension et le contenu. Les dossiers anciens contiennent souvent des
reliquats d'anciennes chaînes de compilation : un fichier classé dans une rubrique n'est pas forcément encore utilisé.</p>
<h3>3) La visionneuse</h3>
<!--img:text_viewer-->
<ul>
<li>Fenêtre séparée, en <b>lecture seule</b> par défaut. <b>Ctrl+E</b> autorise la modification (refusée sur un lecteur
réseau). <b>Ctrl+S</b> enregistre, après une copie <code>.bak</code> du fichier d'origine. L'encodage (DOS ou Windows) et
les fins de ligne sont conservés.</li>
<li>Coloration selon le type de fichier : commandes et outils dans les scripts ; nombres et commentaires en assembleur ;
dans un <code>.HEX</code>, adresse, type et somme de contrôle de chaque enregistrement (somme en rouge si elle est
fausse).</li>
<li><b>Ctrl+F</b> : recherche. <b>F5</b> : recharge le fichier.</li>
</ul>
"""),
    ("tabs", "Les trois onglets", r"""
<p>Le fichier <code>.mtc</code> est découpé en trois onglets, sans perte. L'enregistrement les remet bout à bout, dans
leur ordre d'origine.</p>
<!--img:tabs-->
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Onglet</th><th>Contenu</th></tr>
<tr><td><b>Historique</b></td><td>En-tête et commentaires de modification. Si le repère
<code>/ ***** DECLARATIONS *****</code> est absent, les déclarations sont aussi dans cet onglet.</td></tr>
<tr><td><b>Déclarations</b></td><td>Du repère DECLARATIONS jusqu'au second <code>//</code>.</td></tr>
<tr><td><b>Programme</b></td><td>À partir du second <code>//</code> : les instructions (conditions et actions).</td></tr>
</table>
<p>Un point <b>●</b> sur un onglet signale des lignes modifiées par rapport au disque.</p>
<p>Pour créer l'onglet Déclarations d'un programme qui n'en a pas : <a href="#markers">Repère DECLARATIONS</a>.</p>
"""),
    ("r255", "La barre d'état et R255", r"""
<!--img:statusbar-->
<h3>1) Les éléments de la barre d'état</h3>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Élément</th><th>Signification</th></tr>
<tr><td>Message ou ligne</td><td>Fichier chargé, ou position du curseur (ligne / total)</td></tr>
<tr><td><b>EPROM</b></td><td>Séries 80 et 86 : EPROM à programmer, adresse de début à saisir dans le programmateur (celle
du .HEX) et taux de remplissage.<br><b>Exemple :</b> « EPROM : 2 × 27C010 (paire et impaire) · début 80000H · 133 Ko /
256 Ko (52 %) ».<br>Série 80 (8000H) : 2 × 27C512, n° 1 et n° 2. Série 86 : 80000H → 2 × 27C010, C0000H → 2 × 27C512,
paire et impaire.<br>En rouge si le code ne tient pas, ou si un autre .HEX du dossier occupe les mêmes adresses. Mis à
jour après chaque compilation.</td></tr>
<tr><td><b>R255</b></td><td>Révision du programme (voir ci-dessous). <b>Double-clic</b> : va à la ligne de R255.</td></tr>
<tr><td>Problèmes</td><td>✔ aucun problème, ou ✖ erreurs, ⚠ avertissements, ℹ informations. Un clic ouvre la liste —
<a href="#check">Vérification du code</a></td></tr>
<tr><td>Surveillance</td><td>Variables surveillées, dans leur couleur. Un clic les efface —
<a href="#assist">Surveillance</a></td></tr>
<tr><td>Mode</td><td>Visualisation ou Édition</td></tr>
</table>
<p>L'encodage du fichier se règle dans <b>Fichier &gt; Encodage</b>.</p>
<h3>2) R255 : la révision du programme</h3>
<p>Par convention, le registre <b>R255</b> contient la date de la dernière modification du programme. La valeur est lue
sur la première ligne <code>R255 = …</code> du fichier.</p>
<p>Formats acceptés : <code>JJMMAA</code> ou <code>JJMMAA.NNN</code>.<br>
<b>Exemple :</b> <code>181026</code> (18 octobre 2026), ou <code>181026.001</code> pour une deuxième modification le même
jour.</p>
<ul>
<li>Fond <span style="color:#155724"><b>vert</b></span> : format correct.</li>
<li>Fond <span style="color:#721c24"><b>rouge</b></span> : format incorrect.</li>
</ul>
<p><b>Mettez R255 à jour à chaque modification.</b> Elle sert à nommer l'archive de l'ancienne version, et un message peut
la rappeler à l'enregistrement si elle n'a pas changé (<a href="#edit">Modifier et enregistrer</a>).</p>
"""),
]

_READ_FR = [
    ("view", "Affichage", r"""
<h3>1) Deux vues du même onglet</h3>
<p><b>Scinder</b> (barre d'outils ou menu Affichage) : deux vues du même onglet, l'une sous l'autre.</p>
<p><b>Exemple :</b> la déclaration d'une variable en haut, son utilisation dans le programme en bas.</p>
<p>Le plan du programme, la recherche d'occurrences et la table des mnémoniques agissent sur la <b>dernière vue
cliquée</b>.</p>
<p>Les séparations entre panneaux portent de <b>petits points</b> : c'est la zone de saisie pour les redimensionner. Le
plan du programme reprend à l'ouverture l'état (affiché ou masqué) qu'il avait à la fermeture.</p>
<!--img:view-->
<h3>2) Police et zoom</h3>
<ul>
<li><b>Affichage &gt; Police…</b> : choix de la police.</li>
<li><b>Ctrl+molette</b> : zoom. <b>Ctrl+0</b> : retour à la taille par défaut.</li>
</ul>
<h3>3) Aides visuelles</h3>
<ul>
<li><b>Espaces et tabulations visibles</b> (Ctrl+Maj+W) : points orange pour les espaces, flèches pour les tabulations.
<br><b>Utilité :</b> dans une instruction MTC, la <b>tabulation</b> sépare la condition des actions. Un espace à la place
d'une tabulation change le sens de la ligne.</li>
<li><b>Minimap</b> (à droite de l'éditeur) : aperçu de tout l'onglet, lignes modifiées en vert. Un clic s'y déplace. Les
flèches ▲ ▼ au-dessus passent à l'occurrence précédente / suivante de la variable recherchée.</li>
<li>Les lignes où se trouve une <b>variable surveillée</b> (double-clic) y sont repérées dans la couleur de la variable,
par un trait au bord gauche ; si une ligne en contient plusieurs, la couleur est celle de la dernière surveillée.</li>
<li>Retour à la ligne automatique, ligne courante en rose, minimap : réglables dans
<a href="#settings">Paramètres &gt; Affichage</a>.</li>
</ul>
"""),
    ("notes", "Bloc-notes du MTC", r"""
<p><b>Affichage &gt; Bloc-notes du MTC</b> (bouton <b>Notes</b>) ouvre un bloc-notes rattaché au <b>numéro du MTC</b>
ouvert.</p>
<p><b>But :</b> garder des remarques sur une machine (essais en cours, points à surveiller…) d'une intervention à
l'autre.</p>
<ul>
<li><b>Exemple :</b> <code>MTC034\MTC34.MTC</code>, ses archives et ses copies partagent la même note.</li>
<li>Le texte est enregistré automatiquement, <b>sur ce poste uniquement</b>
(<code>%LOCALAPPDATA%\MTCNotepad\notes</code>).</li>
<li>Vider la note la supprime.</li>
<li>Le bloc-notes s'ouvre automatiquement à l'ouverture d'un programme qui a une note.</li>
</ul>
"""),
    ("search", "Rechercher et remplacer", r"""
<h3>1) Rechercher des occurrences</h3>
<p><b>Édition &gt; Rechercher des occurrences…</b> (Ctrl+F) ouvre la fenêtre Recherche. Le texte sélectionné est repris
automatiquement.</p>
<ul>
<li>La recherche porte sur les <b>trois onglets</b>. Les résultats sont rangés par onglet, avec leur nombre.</li>
<li>Le champ est une <b>liste déroulante</b> : la flèche affiche les 20 dernières recherches de la session (la plus
récente en haut) ; en choisir une relance la recherche.</li>
<li><b>Séquence</b> : chercher <code>0T</code> trouve aussi toutes ses étapes. Les résultats sont classés par étape :
<code>0T</code>, puis les lignes de <code>0T1</code>, puis celles de <code>0T2</code>, <code>0T3</code>… Chaque étape a
un bandeau titré avec son nombre d'occurrences (<code>0T1 (3)</code>), repris à l'impression. Une ligne qui cite deux
étapes apparaît sous chacune.</li>
<li>Colonnes : <b>Ligne</b>, <b>Usage</b> (<b>D</b> déclaration, <b>L</b> lue, <b>E</b> écrite, <b>C</b> commentaire ;
nom complet en infobulle) et <b>Texte</b>.</li>
<li><b>Double-clic</b> sur un résultat : saut à la ligne dans l'éditeur.</li>
<li>La fenêtre est <b>flottante</b>. Un double-clic sur son bandeau supérieur l'agrandit sur toute la hauteur de l'écran
(la largeur ne change pas) ; un second double-clic lui rend sa taille. Pour l'ancrer dans la fenêtre principale, la
faire glisser sur un bord.</li>
<li>Le bouton <b>Imprimer</b> (à droite) imprime la liste des résultats.</li>
</ul>
<p><b>Équations complètes</b> (coché par défaut) : chaque <b>instruction</b> du programme où la variable apparaît est
affichée en entier, sur plusieurs lignes comme dans l'éditeur (même police, mêmes retraits).</p>
<ul>
<li>Chaque instruction a un <b>fond uniforme</b> (blanc et gris en alternance) pour la distinguer de ses voisines.</li>
<li>Les lignes qui contiennent la variable sont en couleur, avec leur lettre (D / L / E). La valeur cherchée est en gras.
Les autres lignes sont en gris.</li>
<li>L'infobulle donne l'instruction résumée « conditions ⇒ actions ».</li>
<li>Un double-clic sur n'importe quelle ligne sélectionne la variable dans l'éditeur.</li>
<li>La souris posée sur une variable affiche sa déclaration, comme dans l'éditeur.</li>
</ul>
<p>Case décochée : une ligne de résultat par occurrence.</p>
<!--img:search-->
<p><b>Options :</b></p>
<ul>
<li><b>Mot entier</b> : « SMA1 » ne trouve pas « SMA11 ».</li>
<li><b>Respecter la casse</b> : majuscules et minuscules sont distinguées.</li>
<li>Le champ de recherche n'accepte que des <b>majuscules</b> : ce qui est tapé (ou repris d'une sélection) y passe en
majuscules. Sans « Respecter la casse », la recherche trouve aussi le texte écrit en minuscules.</li>
<li><b>Hors commentaires</b> : masque les lignes de commentaire (en gris).</li>
</ul>
<h3>2) Références croisées</h3>
<p>Chaque résultat porte son type d'usage. Le total par type est affiché sous le champ de saisie.</p>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Repère</th><th>Usage</th></tr>
<tr><td><b>[Décl.]</b> (vert)</td><td>Déclaration de la variable</td></tr>
<tr><td><b>[Lue]</b></td><td>Variable utilisée dans une condition</td></tr>
<tr><td><b>[Écrite]</b> (rouge)</td><td>Variable commandée par une action</td></tr>
<tr><td><b>[Expr.]</b> (bleu)</td><td>Variable lue dans une expression d'action (calcul)</td></tr>
<tr><td><b>[Comm.]</b> (gris)</td><td>Variable citée dans un commentaire</td></tr>
</table>
<p>La liste <b>Usage</b> filtre sur un type.<br>
<b>Exemple :</b> « Écrite » sur <code>YV12</code> → toutes les instructions qui commandent cette sortie.</p>
<p>Le bouton <b>Références</b> de la <a href="#mnemonics">table des mnémoniques</a> lance cette recherche sur la variable
choisie.</p>
<h3>3) Rechercher / Remplacer</h3>
<p><b>Édition &gt; Rechercher / Remplacer…</b> (Ctrl+H) ouvre une petite fenêtre, qui reste affichée pendant le
travail.</p>
<!--img:replace-->
<ul>
<li><b>Suivant</b> : sélectionne l'occurrence suivante.</li>
<li><b>Remplacer</b> : remplace l'occurrence sélectionnée et passe à la suivante.</li>
<li><b>Tout remplacer</b> : remplace toutes les occurrences en une fois.</li>
<li><b>Variable entière</b> (cochée par défaut) : « SA1 » ne modifie ni « SA11 » ni « SA1:0 ».</li>
<li><b>Ignorer les lignes de commentaire</b> : les commentaires restent intacts.</li>
<li><b>Portée</b> : onglet courant ou trois onglets.</li>
</ul>
<p>Le remplacement exige le <a href="#edit">mode Édition</a>. Un « Tout remplacer » s'annule par un seul Ctrl+Z par
onglet.</p>
"""),
    ("assist", "Infobulles, autocomplétion et surveillance", r"""
<h3>1) Infobulles et Ctrl+clic</h3>
<ul>
<li>Survol d'une variable : sa <b>description</b>, prise dans les déclarations. Si ce commentaire cite d'autres variables
déclarées (exemple : « RECOPIE SQ14 »), leur adresse et leur description sont ajoutées (ligne « ↳ »).</li>
<li>Survol d'une étape : <code>1T5</code> → « étape 5 du grafcet 1T », avec la description de la séquence.</li>
<li><b>Ctrl+clic</b> sur une variable ou une séquence : saut à sa déclaration.</li>
</ul>
<h3>2) Autocomplétion</h3>
<p>En <a href="#edit">mode Édition</a>, les variables déclarées sont proposées dès 2 caractères, avec leur commentaire.</p>
<p><b>Exemple :</b> <code>SQ</code> → « SQ12 – position basse bras ». Entrée ou double-clic insère le nom seul.</p>
<ul>
<li><b>Ctrl+Espace</b> : affiche la liste sans attendre.</li>
<li>Aucune proposition dans un commentaire.</li>
<li>Désactivable dans <a href="#settings">Paramètres &gt; Affichage</a>.</li>
</ul>
<h3>3) Aides à l'écriture des instructions</h3>
<p>Deux options de <a href="#settings">Paramètres</a> (onglet Affichage) :</p>
<ul>
<li><b>Commentaire de la variable</b> : après une action sur une variable déclarée (exemple : « ⇥YV12 »), la touche
<b>Entrée</b> ajoute « ⇥ commentaire » de sa déclaration. Une deuxième fois Entrée : nouvelle ligne.</li>
<li><b>Espaces automatiques</b> : en tapant <code>&amp;</code> ou <code>#</code> dans une condition, un espace est ajouté
de chaque côté. <b>Exemple :</b> <code>1T1&amp;B</code> devient <code>1T1 &amp; B</code>. Le texte existant n'est pas
modifié.</li>
</ul>
<h3>4) Surveiller des variables</h3>
<p><b>Double-clic</b> sur une variable : elle est colorée partout, dans les trois onglets et le volet Original.</p>
<ul>
<li>Jusqu'à <b>10 variables</b> à la fois, chacune avec sa couleur, conservée tant qu'elle est surveillée.</li>
<li>Au-delà de 10, la plus ancienne est remplacée.</li>
<li>Nouveau double-clic : la variable n'est plus surveillée.</li>
</ul>
<!--img:watch-->
<p>La liste est affichée dans la <a href="#r255">barre d'état</a> ; un clic l'efface. <b>Affichage &gt; Effacer la
surveillance des variables</b> fait de même. Le clic droit propose aussi « Surveiller / Ne plus surveiller ».</p>
<p><b>Attention :</b> « SA1 » et « SA1:0 » sont deux variables distinctes.</p>
"""),
    ("context", "Clic droit et signets", r"""
<h3>1) Clic droit dans le code</h3>
<!--img:context-->
<ul>
<li>Annuler / Rétablir, Couper / Copier / Coller, Tout sélectionner (Couper et Coller en mode Édition seulement).</li>
<li>Sur une variable : <b>aller à la déclaration</b>, <b>références</b> (<a href="#search">recherche d'occurrences</a>),
<b>surligner dans les grafcets</b>, <b>surveiller</b>, copier le nom.</li>
<li>Sur une étape <code>1T5</code> : <b>afficher le grafcet 1T</b>.</li>
</ul>
<h3>2) Clic droit dans un grafcet</h3>
<ul>
<li>Sur une étape, une transition ou une action : aller à la ligne du programme, surligner la variable, ses références, sa
déclaration, copier le texte. Avec plusieurs variables : un sous-menu par variable.</li>
<li>Sur une étape, en <a href="#edit">mode Édition</a> : <b>Ajouter un commentaire d'étape…</b> (ou <b>Modifier…</b>).
Le texte est écrit dans le programme sur une ligne <code>/ 3T20 : texte</code>, juste avant la première instruction qui
cite l'étape, et s'affiche en tête du rectangle d'actions. Un texte vide supprime le commentaire ; Ctrl+Z annule.</li>
<li>Sur le fond : ajuster, taille réelle, actualiser, imprimer, exporter en PDF.</li>
</ul>
<p>Voir <a href="#grafcets">Grafcets</a>.</p>
<h3>3) Signets</h3>
<p><b>But :</b> revenir rapidement sur plusieurs endroits du programme pendant une analyse.</p>
<ul>
<li><b>Ctrl+F2</b> : pose ou retire un signet sur la ligne courante. Un clic dans la marge (à droite des numéros de
ligne) fait de même.</li>
<li><b>F2</b> / <b>Maj+F2</b> : signet suivant / précédent. Les boutons ◀ ▶ apparaissent dans la barre d'outils dès qu'un
signet est posé.</li>
<li><b>Édition &gt; Effacer tous les signets</b>.</li>
</ul>
"""),
]

_EDIT_FR = [
    ("edit", "Modifier et enregistrer", r"""
<h3>1) Le mode Édition</h3>
<p><b>Ctrl+E</b> ou le crayon de la barre d'outils. Hors de ce mode, le texte est en <b>lecture seule</b>.</p>
<p>En mode Édition, le fond devient crème. Les lignes ajoutées ou modifiées passent en vert.</p>
<!--img:edit-->
<p><b>Fichier du réseau</b> (lecteur J:, chemin <code>\\serveur\…</code>) : le crayon est <b>gris</b> et verrouillé, un
message l'explique au clic. Il en est de même dans l'éditeur PL/M et la visionneuse. Pour modifier le fichier, le copier
sur C: ou sur une clé USB.</p>
<h3>2) Enregistrer</h3>
<p><b>Ctrl+S</b>, en mode Édition. Après avoir quitté le mode Édition, Enregistrer reste disponible tant que des
modifications ne sont pas enregistrées.</p>
<p>Avant l'enregistrement, un message s'affiche dans les cas suivants :</p>
<ul>
<li>le fichier a été <b>modifié sur le disque</b> par quelqu'un d'autre depuis son ouverture ;</li>
<li><b>R255 n'a pas changé</b> alors que le fichier est modifié (option) ;</li>
<li>la <a href="#check">vérification du code</a> signale encore des <b>problèmes</b> (option, désactivée par
défaut).</li>
</ul>
<p><b>Enregistrer sous…</b> (Ctrl+Shift+S, menu Fichier) : écrit le programme sous un autre nom ou dans un autre
dossier (même encodage), puis l'ouvre à la place de l'original, qui n'est pas modifié. C'est la façon de faire une
copie de travail d'un fichier du réseau. Les messages « R255 inchangée » et « problèmes » s'affichent comme pour
Enregistrer ; pas d'archive ni d'incrément de R255. MTC Notepad refuse d'enregistrer sur un lecteur réseau.</p>
<h3>3) Archive de l'ancienne version</h3>
<p>Selon <a href="#settings">Paramètres &gt; Fichiers</a> (demander, toujours ou jamais), l'ancienne version est copiée
avant l'enregistrement. Le nom de l'archive reprend la valeur R255 de l'<b>ancienne</b> version.</p>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>R255 de l'ancienne version</th><th>Nom de l'archive</th></tr>
<tr><td><code>181026.001</code> (JJMMAA.NNN)</td><td><code>NomOriginal_181026.001.mtc</code>. Si ce fichier existe déjà,
trois choix : le remplacer, enregistrer sans archiver, ou annuler.</td></tr>
<tr><td><code>181026</code> (JJMMAA)</td><td><code>NomOriginal_181026.000.mtc</code>, puis <code>.001</code>,
<code>.002</code>… si le nom existe déjà</td></tr>
</table>
<p>Après l'enregistrement : <a href="#open">Envoyer vers V30_root</a>, puis <a href="#compile">Compiler</a>.</p>
"""),
    ("markers", "Repères DECLARATIONS et plan", r"""
<p>Trois boutons de la barre d'outils insèrent des commentaires normalisés. Ils sont actifs en
<a href="#edit">mode Édition</a>.</p>
<!--img:markers-->
<h3>1) D : repère DECLARATIONS</h3>
<p>Insère <code>/ ***** DECLARATIONS *****</code> avant la ligne courante de l'onglet Historique, après confirmation.</p>
<p><b>Résultat :</b> à l'enregistrement, le fichier est rechargé et les déclarations passent dans leur propre
<a href="#tabs">onglet</a>.</p>
<h3>2) R : titre du plan (Ctrl+Maj+B)</h3>
<p>Dans l'onglet Programme :</p>
<ul>
<li>si la ligne du curseur est un commentaire, il est mis au format
<code>/*****&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;TITRE&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;*****</code>.
Un ancien titre <code>/ ***** TITRE *****</code> est réécrit ; il reste reconnu dans le plan ;</li>
<li>sinon, un repère « NOUVELLE SECTION » est inséré au-dessus, texte sélectionné, prêt à être remplacé.</li>
</ul>
<p>Le titre apparaît dans le <a href="#outline">plan du programme</a>.</p>
<h3>3) r : sous-titre du plan (Ctrl+Alt+B)</h3>
<p>Même principe, au format <code>/ ----- Titre -----</code>. Dans le plan, le sous-titre est affiché en gris, plus petit,
sous le titre R qui le précède. Un repère de l'autre niveau est converti.</p>
"""),
    ("recovery", "Copies de secours et récupération", r"""
<p><b>But :</b> ne pas perdre un travail en cours en cas d'arrêt brutal (coupure, plantage).</p>
<p>Toutes les minutes, les modifications non enregistrées sont copiées dans le dossier personnel
<code>%LOCALAPPDATA%\MTCNotepad</code>.</p>
<ul>
<li>Une copie par fenêtre : plusieurs fenêtres, ou plusieurs utilisateurs qui lancent le programme depuis le réseau, ne se
gênent pas.</li>
<li>Après un arrêt brutal, la <b>restauration</b> des modifications est proposée au démarrage suivant.</li>
<li>La copie est supprimée à l'enregistrement ou à la fermeture normale.</li>
<li>Le nom du poste figure dans le nom des copies : un utilisateur connecté sur deux PC ne voit jamais les copies de
l'autre poste.</li>
</ul>
<p>Les réglages (<code>mtc_notepad.ini</code>) et le journal d'erreurs sont dans le même dossier.</p>
"""),
]

_ANALYSE_FR = [
    ("check", "Vérification du code", r"""
<p>Le code est analysé environ une seconde après la dernière frappe.</p>
<p><b>But :</b> détecter, avant la compilation et le chargement, une écriture que l'automate n'exécutera pas comme prévu.</p>
<!--img:check-->
<h3>1) Où voir les anomalies</h3>
<ul>
<li><b>Soulignement ondulé</b> : <span style="color:#D32F2F"><b>rouge</b></span> pour une erreur,
<span style="color:#B07800"><b>orange</b></span> pour un avertissement, pointillé bleu pour une information.</li>
<li><b>Compteur de la barre d'état</b> (✖ 2 ⚠ 3, ou ✔ Aucun problème) : un clic ouvre la liste.</li>
<li>Panneau <b>Problèmes</b> (F8) : une ligne par anomalie ; un <b>double-clic</b> amène à la ligne du code.
<b>Actualiser</b> (ou F5) relance la vérification.</li>
</ul>
<h3>2) Les trois niveaux</h3>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Niveau</th><th>Exemples</th></tr>
<tr><td><b>Erreurs</b> (✖)<br>écriture fausse</td><td>
<ul>
<li>opérateur ou opérande manquant, condition terminée par un opérateur, condition sans action ;</li>
<li>parenthèse en trop ou non fermée ;</li>
<li>déclaration en double, <b>deux variables à la même adresse</b> d'entrée ou de sortie (exemple : 132/BI/01 ; les
adresses NM peuvent avoir deux noms) ;</li>
<li>étape remise à 0, entrée commandée par le programme, deux entrées temporisées dans une condition ;</li>
<li>restricteur invalide, flag associé incorrect ;</li>
<li><b>appel de routine incorrect</b> (routine non déclarée, arguments différents de la déclaration
<code>USER:</code>) ;</li>
<li>indice hors plage (R, L, E : 0-999 ; SA : 0-99 ; DT : 0-255).</li>
</ul></td></tr>
<tr><td><b>Avertissements</b> (⚠)<br>fonctionnement douteux</td><td>
<ul>
<li>variable ou séquence non déclarée, type de variable indéterminé ;</li>
<li>étape testée mais jamais activée ;</li>
<li>R255 absent ou hors format ;</li>
<li>caractère inattendu dans une condition, commentaire sans tabulation, nombre de séparateurs <code>//</code>
différent de 3 ;</li>
<li><b>condition sans variable active</b> : elle n'est jamais évaluée ;</li>
<li><b>temporisation lancée mais jamais testée</b>, <code>LT</code> testé alors que la temporisation n'est jamais
chargée ;</li>
<li><b>condition qui exige deux étapes d'une même séquence</b> : jamais vraie, une seule étape est active à la fois ;</li>
<li>instruction qui active deux étapes d'une même séquence ;</li>
<li><b>séquence bloquée</b> : étape sans transition de sortie, et aucun forçage pour relancer la séquence ;</li>
<li><b>double espace dans le code</b> (condition, action, nom déclaré) : un seul espace attendu entre deux éléments.
Les commentaires <code>/</code>, les libellés entre apostrophes et le texte après l'action ne sont pas contrôlés.</li>
</ul></td></tr>
<tr><td><b>Informations</b> (ℹ)<br>pistes à examiner</td><td>
<ul>
<li>variable <b>déclarée mais jamais utilisée</b> (sauf descriptions LIBRE ou RESERVE, déclarations sans description,
flags système L0 à L12 et L25) ;</li>
<li>flag L jamais lu ou jamais écrit ;</li>
<li>sortie mise à 1 mais jamais remise à 0.</li>
</ul>Ce ne sont pas des erreurs.</td></tr>
</table>
<h3>3) Vérifications propres à la série</h3>
<p>La série de l'automate (MTC80, MTC86 ou MTC90) est déduite du dossier du programme
(<code>…\mtc80\…</code>, <code>…\mtc86\…</code>, <code>…\mtc90\…</code>). Des contrôles supplémentaires s'appliquent :</p>
<ul>
<li><b>MTC80</b> : écritures acceptées par le MTC86 mais pas par le MTC80 (négation d'une étape <code>\1T5</code> ou
d'une parenthèse, comparaison dans une condition, valeur décimale, multiplication / division, appel de routine
<code>CALLI_</code> / <code>CALLA_</code>…) — voir <a href="#mtc8086-diff">MTC80 et MTC86 : différences</a> ;</li>
<li><b>Limites de l'automate</b> (avertissement) : nombre de déclarations, de séquences, d'étapes, de SA, de flags, de
cartes… ; étape au-delà de 99 (erreur) ;</li>
<li><b>MTC90</b> : carte ou index d'entrée / sortie inexistant sur ce modèle — voir
<a href="#mtc90-wiring">Raccordements</a>.</li>
</ul>
<h3>4) Réglages</h3>
<p><a href="#settings">Paramètres &gt; Vérification du code</a> :</p>
<ul>
<li>activer la vérification ;</li>
<li>message à l'enregistrement s'il reste des problèmes ;</li>
<li>affichage des informations ;</li>
<li><b>mots à ne jamais signaler</b> (noms connus du compilateur mais jamais déclarés…). Jokers acceptés :
<code>R2*</code> ignore R200, R201…</li>
</ul>
<p>Le sens de chaque message est expliqué dans <a href="#mtc-diag">Messages de la vérification</a>.</p>
"""),
    ("gme", "Programmes de GME", r"""
<p>Les <b>GME</b> (GME II « GME2 » et GME II+ « GME2+ ») sont programmés dans le langage MTC. MTC Notepad ouvre,
modifie et vérifie leurs programmes comme ceux des MTC80, MTC86 et MTC90.</p>
<h3>1) Comment MTC Notepad reconnaît un programme de GME</h3>
<ul>
<li>Le fichier est rangé dans un dossier dont le nom commence par <b>GME</b> (<code>D:\GME2</code>,
<code>…\GME2+\GME021\…</code>),</li>
<li>ou le commentaire d'en-tête du programme cite <b>GME</b> (<code>/GME2+ Programme MTC…</code>) et le programme
déclare des entrées / sorties <code>GIO</code> ou des variables de mesure <code>MP</code> (<code>0/GIO/01</code>,
<code>2/MP/16</code>), ou contient une ligne <code>$include</code>.</li>
</ul>
<p>Un programme rangé dans un dossier <code>mtc80</code>, <code>mtc86</code> ou <code>mtc90</code> n'est jamais pris
pour un GME.</p>
<h3>2) Ce qui change</h3>
<ul>
<li><b>Séparateurs</b> : <code>//</code> peut être suivi d'un commentaire (<code>//&nbsp;&nbsp;&nbsp;/ PROGRAM
BEGINNING</code>) ; les trois onglets sont remplis correctement.</li>
<li><b>Fichier de déclarations</b> : la ligne <code>$include GME021B.DEC</code> appelle un second fichier, cherché dans
le dossier du programme. Ses variables et ses routines sont connues de la vérification. S'il est introuvable, la ligne
<code>$include</code> est soulignée.</li>
<li>Ce fichier (<code>.DEC</code>, <code>.FRA</code>…) s'ouvre aussi seul pour être modifié (filtre « Tous les
fichiers ») ; il est alors vérifié comme une liste de déclarations, sans séparateurs ni R255.</li>
<li><b>Routines</b> : une routine déclarée par <code>USER:ASSIGNMEASJOB(S,N;L)</code> s'appelle sans le préfixe :
<code>ASSIGNMEASJOB('MJobA',0;L45)</code>. Le nombre et le type des arguments sont contrôlés ; la virgule est acceptée à
la place du point-virgule, comme le fait le compilateur du GME.</li>
<li><b>Calculs</b> : les fonctions <code>ABS</code> et <code>SIN</code> sont reconnues.</li>
<li><b>Entrées / sorties</b> : leurs adresses sont de la forme <code>0/GIO/01</code>. La table des mnémoniques les
affiche dans la colonne Adresse, avec le nom à côté, comme les <code>BI</code> / <code>BO</code>.</li>
<li><b>Révision</b> : sur un GME, la révision n'est pas toujours dans R255. MTC Notepad prend le premier registre
<code>Rnnn</code> déclaré dont le commentaire contient « date » et « compilation », « programme » ou « version »
(<code>R199&nbsp;&nbsp;'date dernière compilation</code>, <code>R240&nbsp;&nbsp;'Date du programme</code>) ; R255 si
aucun ne correspond. Ce registre remplace R255 partout : barre d'état, vérification, enregistrement (révision
inchangée, incrément automatique, archives), rapport des modifications, cartouches.</li>
</ul>
<h3>3) Compilation</h3>
<p>Un programme de GME est compilé <b>sur la machine</b> : menu 4.4 Contrôle MTC, F6 Compiler, F7 Charger, F8 Départ
MTC. MTC Notepad ne le compile pas : le menu Outils ne propose pas « Compiler… ».</p>
<p>Les fichiers de réglage de la machine et des produits (<code>MACHINES\M0000000.SET</code>,
<code>PRODUCTS\…\P0000000.SET</code>) ne sont pas lus par MTC Notepad.</p>
"""),
    ("mnemonics", "Table des mnémoniques", r"""
<p><b>Affichage &gt; Table des mnémoniques</b> (Ctrl+Maj+M, bouton <b>Mnémo.</b>) : toutes les variables déclarées,
<b>triées par adresse</b> (32/BI/09, 136/BO/30…), puis les variables sans adresse (R, L, E, séquences…) par nom.</p>
<p><b>But :</b> avoir sous les yeux la liste des entrées / sorties et des variables internes, comme sur un schéma
électrique.</p>
<!--img:mnemonics-->
<h3>1) Lire la table</h3>
<ul>
<li>Colonnes : adresse, nom, type, restricteurs, commentaire, <b>L</b> (nombre de lectures : condition ou expression),
<b>E</b> (nombre d'écritures : action ; vide pour les entrées BI), <b>Raccordement</b>.</li>
<li>Une déclaration à plusieurs noms (<code>DT8/LT8</code>) tient sur une ligne.</li>
<li>L'adresse n'est affichée que pour les entrées <b>BI</b> et les sorties <b>BO</b>.</li>
<li>Les variables <b>jamais utilisées</b> dans le programme sont grisées.</li>
<li>Le tri par nom est naturel : DT2 avant DT10.</li>
<li><b>Adresses libres</b> : intercale, en gris, les adresses BI / BO non déclarées de chaque carte, de <b>/00</b> à
la fin de la carte : <b>/31</b> en MTC80 / MTC86 (32 E/S), <b>/23</b> en MTC90 (24 E/S) ; série inconnue : fin du
groupe de 8 entamé. <br><b>Exemple (MTC86) :</b> 32/BI/05 et 32/BI/08 déclarés → 32/BI/00 à 04, 06, 07 et 09 à 31.
Utile pour trouver une entrée ou une sortie disponible.</li>
<li><b>Séparations</b> : affiche les déclarations dans l'ordre du programme, avec les titres de la partie
déclarations. Les adresses libres y figurent aussi, à leur place dans leur carte.</li>
</ul>
<h3>2) Raccordement</h3>
<p>La colonne <b>Raccordement</b> indique où se branche chaque entrée / sortie :</p>
<ul>
<li><b>MTC90</b> : bornier et borne. <b>Exemple :</b> <code>1/BI/09</code> → bornier X2, borne 3.</li>
<li><b>MTC80 / MTC86</b> : carte, index et zone d'entrées. Chaque zone de 8 entrées est réglée en switch ou NAMUR par
cavalier.</li>
</ul>
<p>Cette colonne figure aussi dans l'export Excel.</p>
<h3>3) Filtrer et trier</h3>
<ul>
<li><b>Boutons de gauche</b> : un par type (SA, L, R, E, BI, BO…), avec leur nombre. « Tous » réaffiche tout.</li>
<li><b>Champ de filtre</b> : plusieurs mots possibles (nom, adresse, commentaire).</li>
<li>Un clic sur un en-tête trie la colonne. La largeur des colonnes est mémorisée.</li>
</ul>
<h3>4) Agir</h3>
<ul>
<li><b>Double-clic</b> : va à la déclaration.</li>
<li><b>Références</b> : toutes les occurrences de la variable (<a href="#search">références croisées</a>).</li>
<li><b>Clic droit</b> : copier le nom, le commentaire ou la ligne de déclaration ; références ; aller à la
déclaration.</li>
<li>En <a href="#edit">mode Édition</a>, le <b>nom</b>, l'<b>adresse</b> et le <b>commentaire</b> se modifient dans la table
(clic sur la cellule sélectionnée, ou F2). La ligne est remplacée dans l'éditeur ; Ctrl+Z l'annule.</li>
<li><b>Exporter Excel</b> : le tableau affiché (filtre et type en cours) en .xlsx prêt à imprimer.
Si les <b>séparations</b> sont affichées, elles sont conservées (titre en gras sur fond gris).
<b>Exporter CSV</b> : tout le tableau en texte. Pour un classeur complet : <a href="#dossier">Dossier machine</a>.</li>
</ul>
<h3>5) Menus de l'automate</h3>
<p><b>Affichage &gt; Menus de l'automate</b> : aperçu des menus de l'afficheur de l'automate, reconstitués d'après les
déclarations.</p>
<ul>
<li>Une ligne de commentaire <code>/'POSITIONS'</code> forme un groupe.</li>
<li>Le texte entre apostrophes du commentaire d'une déclaration est affiché à côté de la valeur (63 caractères au
plus).</li>
</ul>
<p><b>Utilité :</b> savoir dans quel menu l'opérateur trouve un réglage. Double-clic : aller à la déclaration.</p>
"""),
    ("readings", "Relevé des valeurs SA / R", r"""
<p><b>Affichage &gt; Relevé des valeurs SA / R</b> (Ctrl+Maj+R, bouton <b>Relevé</b>) : tableau « <b>Valeur relevée</b> /
<b>Variable</b> / <b>Commentaires</b> » de tous les SA, puis de tous les R déclarés.</p>
<p><b>But :</b> noter les réglages de la machine <b>avant</b> d'intervenir, pour pouvoir les remettre à l'identique.</p>
<!--img:readings-->
<ul>
<li>Les cases <b>SA</b> et <b>R</b> choisissent les familles affichées.</li>
<li>La colonne « Valeur relevée » se saisit directement dans la fenêtre.</li>
<li><b>Exporter Excel</b> : fichier .xlsx prêt à imprimer (en-tête répété, filtre, A4).</li>
<li><b>Copier</b> : pour coller directement dans Excel. <b>Ctrl+C</b> copie les cellules sélectionnées ; après
<b>Ctrl+A</b>, tout le tableau avec ses titres.</li>
</ul>
"""),
    ("ioplans", "Plans de câblage BI / BO (MTC80/86)", r"""
<p><b>Outils &gt; Plans de câblage BI (MTC80/86)…</b> et <b>Outils &gt; Plans de câblage BO (MTC80/86)…</b> : classeur
Excel prêt à imprimer, construit d'après les déclarations du programme (même présentation que les classeurs
« MTC-BI » / « MTC-BO » du service, sans macro).</p>
<ul>
<li><b>Une feuille par carte déclarée</b> (BI34, 136BO…), dans la présentation de la feuille « exemple ». Seules les
adresses au format <code>xx/BI/xx</code>, <code>xxx/BI/xx</code>, <code>xx/BO/xx</code> ou <code>xxx/BO/xx</code> sont
prises en compte. Le connecteur est dessiné en colonnes <b>z / b / d</b>, broches 32 à 2 ; chaque case donne le
n° d'entrée ou de sortie et le <b>nom de la variable</b> déclarée à cette adresse.</li>
<li>Une entrée ou une sortie <b>libre</b> (non déclarée) laisse sa case vide. Un nom trop long pour sa case est écrit
dans la taille de police inférieure, jusqu'à ce qu'il tienne (plans et étiquettes).</li>
<li>Les colonnes <b>Connexion interne / externe</b> et <b>Câble/Fil</b>, les cavaliers d'adresse et les réglages
DEBOUNCE / NAMUR des cartes d'entrées se remplissent à la main.</li>
<li>Classeur BI : feuille <b>Afficheur</b>, une étiquette par carte d'entrées (8 lignes × 4 colonnes de noms : index
0-7, 8-15, 16-23, 24-31), imprimées à taille réelle.</li>
<li>Réservé aux MTC80 / MTC86 : rien n'est créé pour un programme MTC90.</li>
<li>Le fichier est enregistré sur ce PC (jamais sur le réseau).</li>
</ul>
"""),
    ("execmenu", "Menu de l'exec (registres)", r"""
<p>Sur un MTC équipé d'un <b>terminal vidéo</b>, la touche de menu de l'automate affiche la liste
<b>« MTC-Registers/SA »</b> (exec anglais) ou <b>« MTC-REGISTRES/SA »</b> (exec français) : les groupes de registres que
l'opérateur peut consulter ou modifier.</p>
<p>Cette liste est construite à partir des <b>déclarations</b> du programme :</p>
<ul>
<li>une ligne <code>/' TITRE</code> de la partie déclarations <b>ouvre</b> un groupe ;</li>
<li>une ligne <code>/''</code> le <b>ferme</b>.</li>
</ul>
<h3>1) Afficher l'écran de l'exec</h3>
<p>Bouton <b>Exec</b> de la barre d'outils, ou <b>Affichage &gt; Écrans de l'exec…</b> : l'écran tel qu'il apparaîtra sur
la machine, dans une fenêtre séparée.</p>
<p><b>Machines concernées :</b> uniquement les MTC à terminal vidéo (80 × 25). Le script de génération du dossier (.CSD,
.BAT) charge alors un exec <code>EXCVnn</code> et/ou des écrans GEM (<code>XGEM…</code>, fichiers .P86).</p>
<p><b>Machines non concernées :</b> les séries 80 et 90, et certains MTC86 (MTC033, MTC459… : tables
<code>M512_014</code>, <code>M522_014</code>, <code>M525_014</code>), qui n'ont qu'un afficheur de deux lignes. Le bouton
n'apparaît pas pour leurs programmes.</p>
<ul>
<li>Langue : celle de l'exec. <code>EXCV11</code> = anglais, les autres = français.</li>
<li>En haut à gauche : le titre du programme (ligne <code>/…/'TITRE</code> de l'historique, sinon le nom du fichier).</li>
<li>L'écran est construit à partir du programme ouvert, modifications non enregistrées comprises. <b>Actualiser</b> le
relit.</li>
</ul>
<h3>2) Contenu des menus</h3>
<p>La fenêtre s'ouvre sur le <b>menu principal</b> de l'exec : MTC-REGISTRES/SA, MTC-SEQUENCES/L-FLAGS, MTC-ENTREE/SORTIE,
DIAGNOSTICS. Un clic ouvre un menu ; le bouton <b>Menu principal</b> y revient.</p>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Menu</th><th>Contenu, dans l'ordre</th></tr>
<tr><td>Registres/SA</td><td>
<ul>
<li>exec anglais seulement : « System registers » (registres propres à l'exec) en tête ;</li>
<li>chaque groupe qui déclare au moins un registre <b>R</b>, dans l'ordre du programme. Le titre est repris <b>tel
quel</b>, espace de tête comprise (d'où les décalages d'un caractère visibles sur la machine) ;</li>
<li>les groupes d'entrées <b>SA</b> (ordre vérifié sur l'écran de MTC409) ;</li>
<li>« REGISTRES NON INCLUS DANS UN GROUPE » et « SA-SWITCHS NON INCLUS DANS UN GROUPE », seulement s'il y a des registres
ou des SA hors groupe (relevé sur MTC358).</li>
</ul></td></tr>
<tr><td>Séquences/L-flags</td><td>flags logiques système, flags associés, groupes qui déclarent des flags L, groupes de
séquences</td></tr>
<tr><td>Entrée/Sortie</td><td>groupes de sorties (adresses BO), puis groupes d'entrées (BI)</td></tr>
</table>
<p>19 lignes par page ; « &lt; MORE &gt; » quand la liste continue ; boutons de page en dessous.</p>
<h3>3) Simuler le clavier du poste</h3>
<p>Le clavier est dessiné sous l'écran (touches cliquables). Le clavier du PC fonctionne aussi.</p>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Touche</th><th>Effet</th><th>Clavier du PC</th></tr>
<tr><td>↑ ↓</td><td>choisir une ligne</td><td>flèches</td></tr>
<tr><td>← →</td><td>page précédente / suivante</td><td>flèches</td></tr>
<tr><td>EX</td><td>entrer dans le menu ou le groupe choisi (liste de ses variables : nom, valeur, commentaire)</td>
<td>Entrée</td></tr>
<tr><td>MENU PRINCIPAL</td><td>remonter d'un niveau</td><td>Échap</td></tr>
<tr><td>SA, L, R, E, T + numéro + ENVOI</td><td>aller à la variable (numéro écrit en bas à gauche)</td><td>Entrée</td></tr>
<tr><td>chiffres + ENVOI sur une variable</td><td>simule une saisie de valeur. <b>Rien n'est écrit</b>, ni dans
l'automate, ni dans le programme</td><td>Entrée</td></tr>
<tr><td>CORRECTION</td><td>efface le dernier chiffre</td><td>Retour arrière</td></tr>
<tr><td>PUPITRE, MODE PRODUCTION/MTC</td><td>ouvrent les écrans GEM</td><td></td></tr>
</table>
<p>FONCTION 1 à 3 ne sont pas utilisées. Une touche sans effet affiche « E020 Invalid key in keyboard input », comme sur
l'automate.</p>
<h3>4) Remarques et liens avec le programme</h3>
<ul>
<li>Un clic sur une entrée va au titre du groupe, dans l'onglet Déclarations. L'infobulle liste ses registres.</li>
<li>À droite, les remarques : titre trop long pour l'écran, groupe vide (il n'apparaît nulle part), registre déclaré hors
de tout groupe.</li>
</ul>
<h3>5) Les lignes /' dans l'éditeur</h3>
<p>Une ligne <code>/'</code> n'est pas un simple commentaire : <b>l'exec la lit</b> pour construire ses menus.</p>
<ul>
<li>Elle est colorée en <b>orange gras</b>, et non en vert comme un commentaire.</li>
<li><b>Infobulle</b> : place du groupe dans le menu (page, ligne, nombre de registres), ou « n'apparaît pas dans le
menu ».</li>
<li><b>Ctrl+clic</b> : ouvre le menu de l'exec sur ce groupe.</li>
<li><b>Plan du programme</b>, rubrique « Lignes /' » : toutes les lignes <code>/'</code> du fichier, dans l'ordre, avec le
nombre de registres de chaque groupe. Un clic y va.</li>
<li>Les boutons <b>R</b> et <b>r</b> ne transforment jamais une ligne <code>/'</code> en repère de plan : le groupe
disparaîtrait du menu.</li>
<li>La vérification signale : groupe non fermé par <code>/''</code>, groupe vide, titre trop long, <code>/'</code> placé
dans la partie programme (probablement non lu par l'exec), registres hors groupe.</li>
</ul>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Bon à savoir</b> : pour qu'un nouveau
réglage soit facile à trouver sur la machine, déclarez le registre dans le groupe qui lui correspond, ou créez un groupe
<code>/' TITRE</code> … <code>/''</code> avec un titre court et explicite.</td></tr></table>
"""),
    ("outline", "Plan du programme", r"""
<p><b>Affichage &gt; Plan du programme</b> (Ctrl+Maj+O) : panneau à gauche qui résume le programme.</p>
<p><b>But :</b> se repérer dans un programme de plusieurs milliers de lignes. Un clic sur une entrée saute à la ligne. Le
plan suit les modifications.</p>
<!--img:outline-->
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Rubrique</th><th>Contenu</th></tr>
<tr><td><b>Séquences</b></td><td>Chaque séquence déclarée, avec sa description et son nombre d'étapes</td></tr>
<tr><td><b>Routines</b></td><td>Les routines utilisateur déclarées (<code>USER:</code>)</td></tr>
<tr><td><b>Sections</b></td><td>Les titres <code>/ ***** TITRE *****</code> (précédés d'un « * ») et, dessous, en gris,
leurs sous-titres <code>/ ----- Titre -----</code></td></tr>
<tr><td><b>Lignes /'</b></td><td>Les titres de groupes lus par l'exec — voir <a href="#execmenu">Menu de l'exec</a></td></tr>
</table>
<p>Pour structurer un programme, créer ces titres avec les boutons <b>R</b> et <b>r</b> :
<a href="#markers">Repères DECLARATIONS et plan</a>.</p>
"""),
    ("grafcets", "Grafcets", r"""
<p><b>Affichage &gt; Afficher les grafcets</b> (F9, ou bouton <b>Grafcets</b>) dessine chaque séquence en notation
GRAFCET, reconstituée à partir des instructions du programme.</p>
<ul>
<li><b>Étape 0</b> = étape initiale (double carré), active à la mise sous tension. Elle est dessinée <b>en haut</b> quand
c'est l'étape de départ (une transition en sort). Quand rien n'en sort et que la séquence est lancée par un forçage
(sous-programme, cycle unique), l'étape 0 est une <b>étape de fin</b> : elle est dessinée là où le cycle se termine, en
général en bas.</li>
<li><b>Transitions</b> = barres horizontales, avec leur réceptivité (condition de passage).</li>
<li><b>Actions</b> = rectangle à droite de l'étape.</li>
</ul>
<p>Pour la lecture d'un grafcet MTC, voir <a href="#mtc-seq">Séquences et étapes</a>.</p>
<!--img:grafcets-->
<h3>1) Naviguer</h3>
<ul>
<li><b>Boutons de séquence</b> (à gauche) : un clic affiche le grafcet. ◀ ▶ : séquence précédente / suivante.</li>
<li><b>Molette</b> : défilement de haut en bas. <b>Ctrl+molette</b> : zoom sous le pointeur. <b>Maj+molette</b> :
défilement de gauche à droite. <b>Glisser</b> :
déplacer. L'aperçu en bas à droite montre la zone visible. <b>Ajuster</b> : largeur de la fenêtre.</li>
<li>Survol d'une étape : sa description. Survol d'une barre : sa réceptivité complète.</li>
<li><b>Double-clic</b> : ligne du programme correspondante.</li>
</ul>
<h3>2) Lire les transitions</h3>
<ul>
<li><b>Conditions</b> (case cochée) : la réceptivité est écrite à côté de chaque barre, « =1 » si elle est toujours
vraie.</li>
<li>Elle est écrite <b>sans l'étape source</b>, déjà dessinée au-dessus de la barre.<br>
<b>Exemple :</b> <code>4T1 &amp; \SQA9</code> est écrit <code>\SQA9</code>. Le texte complet reste dans l'infobulle.</li>
<li>Une transition écrite dans plusieurs instructions affiche chaque condition, séparées par « — ou — ».</li>
<li><b>Conditions sur une ligne</b> : chaque condition sans retour à la ligne (sinon environ 40 caractères par ligne).</li>
<li>La souris sur une variable d'une condition affiche le commentaire de sa déclaration.</li>
</ul>
<h3>3) Lire les actions</h3>
<ul>
<li>Le rectangle d'une étape contient les instructions dont la condition cite l'étape. Une action conditionnelle est écrite
« condition ⇒ action ». La case <b>Actions</b> les masque.</li>
<li>Couleurs : <b style='color:#1B5E20'>vert</b> = mise à 1, <b style='color:#B71C1C'>rouge</b> = remise à 0,
<b style='color:#0D47A1'>bleu</b> = calcul, temporisation, appel (option de <b>Paramètres &gt; Grafcets</b>).</li>
<li>Une action dont la condition cite plusieurs étapes en OU est répétée sur chacune de ces étapes.</li>
<li>Une action qui ne dépend que d'étapes <b>non actives</b> (<code>\1T0 &amp; …</code>) est listée dans le cadre <b>Hors
étapes</b>, sous le grafcet.</li>
<li><b>↪ 5T</b> : l'étape lance la séquence 5T et attend son retour à 5T0 (sous-programme). Un clic affiche 5T.</li>
</ul>
<h3>4) Divergences, retours, forçages</h3>
<ul>
<li><b>Divergence en OU</b> : les transitions qui partent d'une même étape sont côte à côte sous un trait. La suite
normale est au centre, les retours (en bleu) à l'extérieur.</li>
<li><b>Renvois</b> (coché par défaut) : les retours longs sont remplacés par « ↑ 3T0 » / « ↓ 3T2 ». Les retours courts
(1 ou 2 étapes) restent tracés.</li>
<li><b>Forçage</b> (étape activée sans étape source) : <code>↯ Forçage</code> au-dessus de l'étape, une barre violette,
et à côté les conditions de chaque forçage, une par ligne. Si une transition arrive déjà par le haut sur l'étape, le forçage
est une branche à part, à gauche, réunie au trait juste au-dessus de l'étape (convergence en OU) ; sa barre est à la hauteur de celle de la transition.</li>
</ul>
<h3>5) Repérer les anomalies</h3>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Couleur de l'étape</th><th>Signification</th></tr>
<tr><td><b>Orange</b></td><td>étape inatteignable depuis l'étape 0</td></tr>
<tr><td><b>Rouge</b></td><td>étape sans transition de sortie (séquence bloquée)</td></tr>
<tr><td><b>Jaune</b></td><td>étape jamais activée</td></tr>
</table>
<h3>6) Liens entre séquences</h3>
<ul>
<li><code>⇄ 19T0</code> : la condition dépend d'une étape d'une autre séquence.</li>
<li><code>→ 19T1</code> : l'instruction active une étape d'une autre séquence.</li>
<li>Bouton <b>Liens</b> : quelle étape pose un flag attendu par une autre séquence, quelle transition attend l'étape d'une
autre séquence, quels sous-programmes sont appelés. Double-clic : affiche la séquence qui attend.</li>
<li>L'infobulle d'une transition indique qui pose les flags qu'elle attend. L'infobulle d'une étape indique quelles
transitions attendent ce qu'elle pose.</li>
</ul>
<h3>7) Trouver une variable</h3>
<p>Champ <b>Variable</b> (Ctrl+F), un ou plusieurs noms : <code>SQ12</code>, <code>L5, 1T3</code>.</p>
<ul>
<li>Les transitions, actions et étapes qui les utilisent sont surlignées en orange, dans toutes les séquences.</li>
<li>Les boutons des séquences concernées sont cerclés d'orange, avec « ● n ».</li>
<li>Un clic sur une variable du dessin fait de même ; un second clic efface.</li>
</ul>
<h3>8) Imprimer, exporter</h3>
<ul>
<li><b>Imprimer…</b> : la séquence affichée ou tous les grafcets, au choix dans le dialogue d'impression ; même mise en page que le PDF.</li>
<li><b>Exporter PDF</b> : une page par séquence, avec cartouche (automate, grafcet, déclaration, R255, date, page).</li>
<li><b>Actualiser</b> : relit le programme de l'éditeur.</li>
</ul>
<p><b>Mise en page :</b> deux étapes qui se suivent sans divergence sont dans le même axe. Une liaison fait au plus deux
coudes ; une barre n'est jamais sur un coude ; un croisement est dessiné avec un petit pont. Des liaisons longues vers une
même étape se rejoignent dès que possible (un seul trait au lieu de traits parallèles).</p>
"""),
    ("compare", "Comparer avec une autre version", r"""
<h3>1) Les modifications en cours</h3>
<p>Les lignes <b>ajoutées ou modifiées</b> depuis l'ouverture sont en <b>vert</b>. La minimap les repère.</p>
<p><b>F7 / Maj+F7</b> : modification suivante / précédente.</p>
<h3>2) Afficher l'original</h3>
<p>Bouton <b>Comparer</b>, ou menu Affichage : la version du disque s'affiche dans un volet à droite. À la première
ouverture de la session, deux bulles s'affichent brièvement au centre des volets : « Glisser ici un projet pour ouvrir » à gauche, « Glisser ici un projet pour
comparer » à droite.</p>
<!--img:compare-->
<ul>
<li>Lignes modifiées ou supprimées : en rouge pâle. Un trait vert indique où des lignes ont été ajoutées.</li>
<li>Des lignes grises de remplissage alignent les deux volets. Elles ne sont jamais écrites dans le fichier. Le défilement
est synchronisé.</li>
<li>Un clic sur une ligne surligne en jaune la ligne correspondante dans l'autre volet.</li>
<li>Chaque programme utilise <b>ses propres déclarations</b> : dans le volet de droite, l'infobulle d'une variable, le
<b>Ctrl+clic</b> et le clic droit (« Aller à la déclaration », « Copier la déclaration ») donnent la déclaration du
programme comparé, et le Ctrl+clic y saute dans le volet de droite.</li>
<li>À droite des onglets : compteur « n / N » ; bouton <b>≠</b> (seulement les lignes modifiées, avec 2 lignes de
contexte) ; <b>▲ ▼</b> (modification précédente / suivante).</li>
</ul>
<h3>3) Comparer avec un autre fichier</h3>
<p><b>Affichage &gt; Comparer avec un autre fichier…</b> (Ctrl+Maj+D).</p>
<p><b>Exemples :</b> une ancienne version, une archive, le programme d'une machine identique.</p>
<ul>
<li>Le fichier s'affiche dans le volet de droite. La barre d'état donne le nombre de lignes différentes par onglet.</li>
<li><b>Revenir à la comparaison avec le disque</b>, ou la croix du volet : retour au mode normal.</li>
<li>Raccourci : l'original étant affiché, <b>glisser un programme sur le volet de droite</b> pour le comparer. Pendant le
glisser, une bulle indique l'action : <b>Comparer</b> au-dessus du volet de droite, <b>Ouvrir</b> au-dessus du volet de
gauche (le programme remplace alors le document de travail).</li>
</ul>
<p><b>Attention :</b> après un enregistrement, la version de référence devient la nouvelle version ; les zones vertes
disparaissent. Pour garder une trace des modifications, imprimer la <a href="#report">fiche de tests</a>
<b>avant</b> d'enregistrer.</p>
"""),
]

_PRINT_FR = [
    ("print", "Imprimer et exporter en PDF", r"""
<p><b>Fichier &gt; Imprimer…</b> (Ctrl+P) et <b>Fichier &gt; Exporter en PDF…</b> impriment le programme complet :
historique, déclarations, programme.</p>
<ul>
<li>Impression en <b>texte</b> : net à tout zoom, sélectionnable dans le PDF.</li>
<li><b>Numéros de ligne</b> et <b>commentaires en vert</b>. Sur une imprimante noir et blanc, tout est en noir.</li>
<li><b>Cartouche</b> en bas de chaque page : automate, révision R255, date, numéro de page.</li>
</ul>
<p>Les grafcets s'exportent depuis leur fenêtre (<a href="#grafcets">Grafcets &gt; Exporter</a>). Pour tout produire en
une fois : <a href="#dossier">Dossier machine</a>.</p>
"""),
    ("dossier", "Dossier machine", r"""
<p><b>Fichier &gt; Dossier machine…</b> génère en une fois la documentation de la machine, dans le dossier choisi.</p>
<p><b>But :</b> constituer ou mettre à jour le dossier papier de la machine après une intervention.</p>
<p>Cocher les éléments voulus, puis choisir le dossier.</p>
<!--img:dossier-->
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Fichier</th><th>Contenu</th></tr>
<tr><td><code>&lt;automate&gt;_dossier_machine.xlsx</code></td><td>Feuilles prêtes à imprimer :
<ul>
<li><i>Entrées-Sorties</i> : par carte, avec les adresses libres ;</li>
<li><i>Mnémoniques</i> : avec le nombre de lectures et d'écritures de chaque variable ;</li>
<li><i>Relevé SA-R</i> ;</li>
<li><i>Anomalies</i> : le contenu du panneau Problèmes.</li>
</ul></td></tr>
<tr><td><code>&lt;automate&gt;_programme.pdf</code></td><td>Le programme, comme <a href="#print">Exporter en PDF</a></td></tr>
<tr><td><code>&lt;automate&gt;_grafcets.pdf</code></td><td>Une page par séquence, avec cartouche</td></tr>
</table>
"""),
    ("report", "Fiche de tests (rapport de modifications)", r"""
<p><b>Affichage &gt; Rapport de modifications…</b> (ou bouton <b>Rapport</b>, visible quand une modification est en cours)
prépare la <b>fiche de tests</b>.</p>
<p><b>But :</b> tester chaque modification, une par une, avant de remettre la machine en production, et garder une trace
signée.</p>
<!--img:report-->
<h3>1) Contenu de la fiche</h3>
<ul>
<li><b>Cartouche</b> : automate, version de référence, révision R255, date, testeur, visa.</li>
<li><b>Programme</b> : chaque instruction modifiée, original et modifié côte à côte (numéros de ligne, séquence
concernée).
<ul>
<li>L'instruction est montrée <b>en entier</b> : lignes modifiées en gras, reste de l'instruction en gris.</li>
<li>Dessous, un <b>tableau des déclarations</b> des variables citées, pour faciliter la lecture.</li>
<li>Une zone « Test à réaliser / résultat » et des cases OK / NOK.</li>
</ul></li>
<li><b>Déclarations</b> modifiées, puis une zone d'observations.</li>
</ul>
<h3>2) Version de référence</h3>
<p>Par défaut : la version enregistrée sur le disque. Sans modification en cours, la version antérieure est demandée (dans
le dossier du fichier, où se trouvent les archives). <b>Autre version…</b> permet d'en choisir une autre.</p>
<h3>3) Sortie</h3>
<p><b>Imprimer</b>, <b>Exporter en PDF</b> (A4 paysage) ou <b>Exporter en Excel</b>.</p>
<p>La fiche n'écrit rien dans l'historique du programme : rédiger l'historique soi-même.</p>
"""),
]

_SETUP_FR = [
    ("settings", "Paramètres", r"""
<p><b>Édition &gt; Paramètres…</b> : six onglets.</p>
<ul>
<li><b>Appliquer</b> : applique sans fermer la fenêtre.</li>
<li><b>Valeurs par défaut</b> : remet les réglages d'origine, sauf la langue, le dossier de travail, la source de mise à
jour et les mots exclus de la vérification.</li>
<li>Le changement de langue s'applique au prochain démarrage.</li>
</ul>
<h3>1) Affichage</h3>
<!--img:settings_display-->
<p>Langue, police et taille, espaces et tabulations visibles, retour à la ligne, minimap, ligne courante, autocomplétion,
texte sous les icônes de la barre d'outils.</p>
<ul>
<li><b>Aide à l'écriture des actions</b> : après une action sur une variable déclarée (<code>⇥YV12</code>),
<b>Entrée</b> ajoute <code>⇥ commentaire</code> de sa déclaration. Entrée une deuxième fois : nouvelle ligne.</li>
<li><b>Espaces automatiques</b> : en tapant <code>&amp;</code> ou <code>#</code> dans une condition, un espace est ajouté
de chaque côté. <b>Exemple :</b> <code>1T1&amp;B</code> devient <code>1T1 &amp; B</code>. Le texte existant n'est pas
modifié.</li>
</ul>
<h3>2) Comparaison</h3>
<!--img:settings_compare-->
<p>Défilement synchronisé, surlignage de la ligne correspondante, alignement des deux volets ; surveillance par
double-clic et ses 10 couleurs.</p>
<h3>3) Grafcets</h3>
<!--img:settings_grafcets-->
<p>Affichage des conditions de passage, sur une ou plusieurs lignes (aperçu) ; couleur des actions.</p>
<h3>4) Fichiers</h3>
<!--img:settings_files-->
<p>Archivage de l'ancienne version, message si R255 n'a pas changé, dossier de travail et espace de travail,
notifications discrètes, bouton Envoyer vers V30_root, ouverture par numéro et dossiers de recherche, association des
fichiers .mtc, dossier des schémas électriques, messages de confirmation.</p>
<h3>5) Vérification du code</h3>
<!--img:settings_check-->
<p>Vérification continue, message à l'enregistrement, informations de cohérence, mots à ne jamais signaler — voir
<a href="#check">Vérification du code</a>.</p>
<h3>6) Mises à jour</h3>
<!--img:settings_update-->
<p>Emplacement du fichier <code>latest.txt</code> et vérification au démarrage — voir
<a href="#update">Mises à jour</a>.</p>
"""),
    ("update", "Mises à jour", r"""
<p><b>À propos &gt; Rechercher une mise à jour…</b> lit le fichier <code>latest.txt</code>, situé dans le dossier ou à
l'adresse indiqués dans <a href="#settings">Paramètres &gt; Mises à jour</a>.</p>
<p>Emplacement par défaut : <code>J:\DGBB\Methodes\Automatismes\Program\BDAutom\MTCNotepad</code>.</p>
<p>Le fichier contient trois lignes : <code>version=</code>, <code>url=</code>, <code>notes=</code>.</p>
<ul>
<li>Une vérification automatique au démarrage peut être activée.</li>
<li>Si une version plus récente existe, <b>Ouvrir l'emplacement</b> affiche le dossier de la nouvelle version.</li>
<li>L'historique des versions : <b>À propos &gt; Historique des versions…</b>.</li>
</ul>
"""),
    ("keys", "Raccourcis clavier", r"""
<h3>1) Fichier et édition</h3>
""" + _T + r"""
<tr><td><b>Ctrl+O</b></td><td>Ouvrir</td><td><b>Ctrl+S</b></td><td>Enregistrer</td></tr>
<tr><td><b>Ctrl+Shift+S</b></td><td>Enregistrer sous</td><td></td><td></td></tr>
<tr><td><b>Ctrl+W</b></td><td>Fermer le fichier</td><td><b>Ctrl+P</b></td><td>Imprimer</td></tr>
<tr><td><b>Ctrl+E</b></td><td>Mode Édition</td><td><b>Ctrl+Z / Ctrl+Y</b></td><td>Annuler / Rétablir</td></tr>
<tr><td><b>Ctrl+F</b></td><td>Rechercher des occurrences</td><td><b>Ctrl+H</b></td><td>Rechercher / Remplacer</td></tr>
<tr><td><b>Ctrl+Espace</b></td><td>Autocomplétion</td><td><b>Ctrl+clic</b></td><td>Aller à la déclaration</td></tr>
<tr><td><b>Ctrl+Maj+B</b></td><td>Repère de plan (titre)</td><td><b>Ctrl+Alt+B</b></td><td>Repère de plan (sous-titre)</td></tr>
<tr><td><b>Ctrl+F2</b></td><td>Poser / retirer un signet</td><td><b>F2 / Maj+F2</b></td><td>Signet suivant / précédent</td></tr>
</table>
<h3>2) Affichage et analyse</h3>
""" + _T + r"""
<tr><td><b>F9</b></td><td>Grafcets</td><td><b>Ctrl+Maj+O</b></td><td>Plan du programme</td></tr>
<tr><td><b>Ctrl+Maj+M</b></td><td>Table des mnémoniques</td><td><b>Ctrl+Maj+R</b></td><td>Relevé des valeurs SA / R</td></tr>
<tr><td><b>F5</b></td><td>Actualiser la vérification</td><td><b>F8</b></td><td>Panneau Problèmes</td></tr>
<tr><td><b>F7 / Maj+F7</b></td><td>Modification suivante / précédente</td><td><b>Ctrl+Maj+D</b></td><td>Comparer avec un autre fichier</td></tr>
<tr><td><b>Ctrl+Maj+W</b></td><td>Espaces visibles</td><td><b>Ctrl+molette</b></td><td>Zoom du texte</td></tr>
<tr><td><b>Ctrl+0</b></td><td>Taille de police par défaut</td><td><b>Ctrl+F9</b></td><td>Compiler</td></tr>
<tr><td><b>F1</b></td><td>Cette aide</td><td><b>Alt+← / Alt+→</b></td><td>Page d'aide précédente / suivante</td></tr>
</table>
"""),
]

# ======================================================================================================== EN
_START_EN = [
    ("intro", "Overview", r"""
<p>MTC Notepad is used to <b>read</b>, <b>edit</b> and <b>compile</b> the programs of <b>MTC</b> controllers
(<code>.mtc</code> files) of the 80, 86 and 90 series.</p>
<p><b>Purpose:</b> work on an existing program without damaging it. The original file is respected: encoding, line endings
and characters are kept.</p>
<p><b>Safety:</b> the file is changed only if you switch to <b>Edit mode</b>, then save. Saving goes through a temporary
file, read back before it replaces the original.</p>
<!--img:main_window-->
<h3>1) The window</h3>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Area</th><th>Role</th><th>See</th></tr>
<tr><td>Menus</td><td>File, Edit, View, Tools, About</td><td><a href="#keys">Shortcuts</a></td></tr>
<tr><td>Toolbar</td><td>Edit mode, markers, grafcets, tables, comparison</td>
<td><a href="#toolbar">The toolbar</a></td></tr>
<tr><td>Tabs</td><td>History, Declarations, Program</td><td><a href="#tabs">The three tabs</a></td></tr>
<tr><td>Editor and minimap</td><td>The coloured code. On the right: an overview of the whole tab, changed lines in green</td>
<td><a href="#view">Display</a></td></tr>
<tr><td>Status bar</td><td>Position, EPROM, R255, problems, watch, mode</td>
<td><a href="#r255">Status bar and R255</a></td></tr>
</table>
<h3>2) The steps of a job</h3>
<ol>
<li><b>Open</b> the program: Ctrl+O, then the project number — <a href="#open">Opening a file</a>.</li>
<li><b>Analyse</b>: <a href="#search">search</a>, <a href="#mnemonics">mnemonics table</a>,
<a href="#grafcets">grafcets</a>, <a href="#outline">program outline</a>.</li>
<li><b>Edit</b>: <a href="#edit">Edit mode</a> (Ctrl+E), change, update R255, save (Ctrl+S).</li>
<li><b>Check</b>: <a href="#check">code check</a>, <a href="#compare">comparison</a> with the original,
<a href="#report">test sheet</a>.</li>
<li><b>Compile</b> to get the .HEX file (Tools menu, Ctrl+F9) — <a href="#compile">Compiling a program</a>.</li>
</ol>
<p>To understand the controller itself, see the chapter <a href="#mtc-principe">Understanding the MTC</a>.</p>
"""),
    ("toolbar", "The toolbar", r"""
<p>Buttons are grouped by use. Hovering over a button shows its name and shortcut. The <b>text under icons</b> option
(<a href="#settings">Settings &gt; Display</a>) adds a short label.</p>
<!--img:toolbar-->
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Button</th><th>Role</th><th>Shortcut</th></tr>
<tr><td>Edit (pencil)</td><td>Switches from View mode (read-only) to Edit mode —
<a href="#edit">Editing and saving</a></td><td>Ctrl+E</td></tr>
<tr><td>Undo / Redo</td><td>Undoes or redoes the last change</td><td>Ctrl+Z / Ctrl+Y</td></tr>
<tr><td>Decl. (<b>D</b>)</td><td>Inserts the DECLARATIONS marker — <a href="#markers">Markers</a></td><td></td></tr>
<tr><td>Title R / Subtitle r</td><td>Inserts an outline marker — <a href="#markers">Markers</a></td>
<td>Ctrl+Shift+B / Ctrl+Alt+B</td></tr>
<tr><td>Grafcets</td><td><a href="#grafcets">Grafcets</a> of the sequences</td><td>F9</td></tr>
<tr><td>Mnemonics</td><td><a href="#mnemonics">Mnemonics table</a></td><td>Ctrl+Shift+M</td></tr>
<tr><td>Readings</td><td><a href="#readings">SA / R readings sheet</a></td><td>Ctrl+Shift+R</td></tr>
<tr><td>Notes</td><td><a href="#notes">MTC notepad</a></td><td></td></tr>
<tr><td>Drawings</td><td>Opens the MTC's electrical drawings folder (folder set in <a href="#settings">Settings</a>)</td>
<td></td></tr>
<tr><td>Split</td><td>Two views of the same tab — <a href="#view">Display</a></td><td></td></tr>
<tr><td>Compare</td><td>Shows the version on disk alongside — <a href="#compare">Comparing</a></td><td></td></tr>
<tr><td>Report</td><td><a href="#report">Test sheet</a> (visible while a change is in progress)</td><td></td></tr>
<tr><td>Exec</td><td><a href="#execmenu">Exec screens</a> (visible when a program is open)</td><td></td></tr>
<tr><td>GEM</td><td><a href="#compile-p86">PL/M editor</a> (visible if the folder holds .P86 files)</td><td></td></tr>
<tr><td>Bookmark ◀ / ▶</td><td>Previous / next bookmark (visible once a bookmark is set) —
<a href="#context">Bookmarks</a></td><td>Shift+F2 / F2</td></tr>
<tr><td>Orange folder</td><td>Send to V30_root (when relevant) — <a href="#open">Opening</a></td><td></td></tr>
<tr><td>Blue folder (right)</td><td>Opens <code>C:\V30_root</code> in Explorer — <a href="#open">Opening</a></td><td></td></tr>
</table>
<p>Compilation and the tools (MTC90 loading, menu preview…) are in the <b>Tools</b> menu —
<a href="#compile">Compiling a program</a>.</p>
"""),
    ("open", "Opening a file", r"""
<h3>1) Opening by project number</h3>
<p><b>File &gt; Open…</b> (Ctrl+O) first asks for a <b>project number</b>.</p>
<p>While a program loads, a <b>progress bar</b> at the bottom left shows the current step (reading, tabs, reference
version).</p>
<p>When the software starts, the logo (the one shown in the centre when no program is open) and the version number
are shown while it loads; the window then fades in.</p>
<p><b>Example:</b> entering <code>415</code> → the <code>MTC415</code> folder is searched for in the network folders set in
<a href="#settings">Settings &gt; Files</a> (by default <code>MTC80</code>, <code>MTC86</code> and <code>MTC90</code>),
then <code>MTC415.mtc</code> is opened.</p>
<p>The <b>Choose…</b> button opens the usual file dialog. This entry window can be disabled in the settings.</p>
<!--img:open-->
<h3>2) Other ways to open</h3>
<ul>
<li><b>Drag and drop</b> a file onto the window.</li>
<li><b>V30_root</b> button (blue folder, right of the toolbar): opens <code>C:\V30_root</code> in Explorer.</li>
<li><b>File &gt; Recent files</b>: the last 10 files opened. Hovering over an entry shows its full path.</li>
<li><b>Double-click in Windows Explorer</b>: enable <a href="#settings">Settings &gt; Files</a> &gt; <b>Associate .mtc
files with MTC Notepad</b>. The association is made for the user's session, without administrator rights.
<b>Dissociate</b> removes it.</li>
<li><b>Workspace</b> (left panel): folder tree and <a href="#workspace">project files</a>.</li>
</ul>
<h3>3) Several files, closing</h3>
<ul>
<li><b>File &gt; Open in a new window…</b>: a second program in another window, to compare or copy from one to the other.
Each window has its own recovery copy.</li>
<li><b>File &gt; Close</b> (Ctrl+W), or the cross at the corner of the tabs: closes the file without leaving the
application. Unsaved changes are offered for saving.</li>
</ul>
<p><b>Network file</b> (J: drive, <code>\\server\…</code> path): it is <b>read-only</b>. To edit it, copy it to C: or a
USB stick.</p>
<h3>4) Send to V30_root</h3>
<p><b>Purpose:</b> put the program in the compilation folder.</p>
<p>The orange <b>Send to V30_root</b> button appears when these three conditions are met:</p>
<ul>
<li>a folder named after the project exists in <code>C:\V30_root\mtc80|mtc86|mtc90\appli</code>;</li>
<li>the program was not opened from that folder;</li>
<li>the open program is the same as the version on disk (saved).</li>
</ul>
<p>After confirmation (the dates of both files are shown), the <code>.mtc</code> in the V30_root folder is replaced by the
open program. It is then ready to be <a href="#compile">compiled</a>.</p>
"""),
    ("workspace", "Workspace and project files", r"""
<p>A program folder holds more than the <code>.MTC</code>: GEM screens, routines, compilation scripts, listings, notes…
The <b>workspace</b> (left panel) presents them.</p>
<p>It appears when a program is opened. The panel's cross hides it until the next program. With no program open, it
offers an <b>Open a program…</b> button.</p>
<h3>1) The two parts of the panel</h3>
<ul>
<li><b>Upper part</b>: the folder tree, limited to <code>.MTC</code> programs. A double-click opens another program.</li>
<li><b>Lower part</b>: the <b>project files</b> (folder of the open program), sorted by role. The open program is in
bold. The last-modified date is on the right. The ⟳ button refreshes the list, for example after a compilation.</li>
<li><b>Right-click</b>: opens the folder in Explorer, or selects the clicked file there.</li>
</ul>
<!--img:workspace-->
<h3>2) The sections</h3>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Section</th><th>Files</th><th>Double-click</th></tr>
<tr><td>PL/M screens and routines</td><td><code>.P86</code> (GEM screens), <code>.PLM</code>, <code>.LIT</code>,
<code>.USR</code>, and <code>.MAN</code>: MTC code linking the keyboard / GEM panel to the program for manual actions
(generated with the panels)</td>
<td><a href="#compile-p86">PL/M editor</a>; <code>.MAN</code>: viewer with MTC colouring and tooltips for the variables of
the open program</td></tr>
<tr><td>Assembler sources</td><td><code>.ASM</code>, <code>.SRC</code> (example: MESxx message PROMs)</td>
<td>viewer</td></tr>
<tr><td>Compilation scripts</td><td><code>.CSD</code>, <code>.CS</code>, <code>.BAT</code>…</td><td>viewer</td></tr>
<tr><td>Compilation results</td><td><code>.HEX</code>, <code>.MAP</code>, listings</td><td>viewer</td></tr>
<tr><td>Notes and documentation</td><td><code>.TXT</code>, <code>.DOC</code>, <code>LISEZ.MOI</code>…</td><td>viewer</td></tr>
<tr><td>Other text files</td><td>files whose role is not recognised</td><td>viewer</td></tr>
<tr><td>Backups</td><td><code>.bak</code> (collapsed section)</td><td>viewer</td></tr>
</table>
<p><b>Binary files</b> (Intel tools, objects, executives, exec tables, spreadsheets) are not listed: their number is shown
under the list.</p>
<p><b>Caution:</b> sorting is based on extension and content. Old folders often hold leftovers of former compilation
chains: a file listed in a section is not necessarily still in use.</p>
<h3>3) The viewer</h3>
<!--img:text_viewer-->
<ul>
<li>Separate window, <b>read-only</b> by default. <b>Ctrl+E</b> allows editing (refused on a network drive).
<b>Ctrl+S</b> saves, after a <code>.bak</code> copy of the original file. Encoding (DOS or Windows) and line endings are
kept.</li>
<li>Colouring by file type: commands and tools in scripts; numbers and comments in assembler; in a <code>.HEX</code>,
address, type and checksum of each record (checksum in red if wrong).</li>
<li><b>Ctrl+F</b>: search. <b>F5</b>: reloads the file.</li>
</ul>
"""),
    ("tabs", "The three tabs", r"""
<p>The <code>.mtc</code> file is split into three tabs, without loss. Saving puts them back end to end, in their original
order.</p>
<!--img:tabs-->
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Tab</th><th>Content</th></tr>
<tr><td><b>History</b></td><td>Header and change comments. If the <code>/ ***** DECLARATIONS *****</code> marker is
missing, the declarations are also in this tab.</td></tr>
<tr><td><b>Declarations</b></td><td>From the DECLARATIONS marker to the second <code>//</code>.</td></tr>
<tr><td><b>Program</b></td><td>From the second <code>//</code>: the statements (conditions and actions).</td></tr>
</table>
<p>A dot <b>●</b> on a tab shows lines changed compared with the disk.</p>
<p>To create the Declarations tab of a program that has none: <a href="#markers">DECLARATIONS marker</a>.</p>
"""),
    ("r255", "Status bar and R255", r"""
<!--img:statusbar-->
<h3>1) The items of the status bar</h3>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Item</th><th>Meaning</th></tr>
<tr><td>Message or line</td><td>File loaded, or cursor position (line / total)</td></tr>
<tr><td><b>EPROM</b></td><td>80 and 86 series: EPROM to program, start address to enter in the programmer (that of the
.HEX) and fill rate.<br><b>Example:</b> “EPROM: 2 × 27C010 (even and odd) · start 80000H · 133 KB / 256 KB (52 %)”.<br>
80 series (8000H): 2 × 27C512, no. 1 and no. 2. 86 series: 80000H → 2 × 27C010, C0000H → 2 × 27C512, even and odd.<br>
In red if the code does not fit, or if another .HEX of the folder uses the same addresses. Updated after each
compilation.</td></tr>
<tr><td><b>R255</b></td><td>Program revision (see below). <b>Double-click</b>: goes to the R255 line.</td></tr>
<tr><td>Problems</td><td>✔ no problem, or ✖ errors, ⚠ warnings, ℹ information. A click opens the list —
<a href="#check">Code check</a></td></tr>
<tr><td>Watch</td><td>Watched variables, in their colour. A click clears them — <a href="#assist">Watching</a></td></tr>
<tr><td>Mode</td><td>View or Edit</td></tr>
</table>
<p>The file encoding is set in <b>File &gt; Encoding</b>.</p>
<h3>2) R255: the program revision</h3>
<p>By convention, register <b>R255</b> holds the date of the last change to the program. The value is read from the first
<code>R255 = …</code> line of the file.</p>
<p>Accepted formats: <code>DDMMYY</code> or <code>DDMMYY.NNN</code>.<br>
<b>Example:</b> <code>181026</code> (18 October 2026), or <code>181026.001</code> for a second change on the same day.</p>
<ul>
<li><span style="color:#155724"><b>Green</b></span> background: correct format.</li>
<li><span style="color:#721c24"><b>Red</b></span> background: wrong format.</li>
</ul>
<p><b>Update R255 at each change.</b> It is used to name the archive of the old version, and a message can remind you at
save time if it has not changed (<a href="#edit">Editing and saving</a>).</p>
"""),
]

_READ_EN = [
    ("view", "Display", r"""
<h3>1) Two views of the same tab</h3>
<p><b>Split</b> (toolbar or View menu): two views of the same tab, one above the other.</p>
<p><b>Example:</b> a variable's declaration at the top, its use in the program at the bottom.</p>
<p>The program outline, the occurrence search and the mnemonics table act on the <b>last view clicked</b>.</p>
<p>The separators between panels carry <b>small dots</b>: this is where you grab them to resize. The program outline gets
back, on opening, the state (shown or hidden) it had when closed.</p>
<!--img:view-->
<h3>2) Font and zoom</h3>
<ul>
<li><b>View &gt; Font…</b>: choice of font.</li>
<li><b>Ctrl+wheel</b>: zoom. <b>Ctrl+0</b>: back to the default size.</li>
</ul>
<h3>3) Visual aids</h3>
<ul>
<li><b>Visible spaces and tabs</b> (Ctrl+Shift+W): orange dots for spaces, arrows for tabs.<br><b>Why:</b> in an MTC
statement, the <b>tab</b> separates the condition from the actions. A space instead of a tab changes the meaning of the
line.</li>
<li><b>Minimap</b> (right of the editor): overview of the whole tab, changed lines in green. A click moves there. The
▲ ▼ arrows above it go to the previous / next occurrence of the searched variable.</li>
<li>The lines holding a <b>watched variable</b> (double-click) are marked there in the variable's colour, by a stroke on
the left edge; when a line holds several, the colour is that of the last one watched.</li>
<li>Word wrap, current line in pink, minimap: set in <a href="#settings">Settings &gt; Display</a>.</li>
</ul>
"""),
    ("notes", "MTC notepad", r"""
<p><b>View &gt; MTC notepad</b> (<b>Notes</b> button) opens a notepad attached to the <b>number of the open MTC</b>.</p>
<p><b>Purpose:</b> keep remarks about a machine (tests in progress, points to watch…) from one job to the next.</p>
<ul>
<li><b>Example:</b> <code>MTC034\MTC34.MTC</code>, its archives and its copies share the same note.</li>
<li>The text is saved automatically, <b>on this computer only</b> (<code>%LOCALAPPDATA%\MTCNotepad\notes</code>).</li>
<li>Emptying the note deletes it.</li>
<li>The notepad opens automatically when a program that has a note is opened.</li>
</ul>
"""),
    ("search", "Search and replace", r"""
<h3>1) Finding occurrences</h3>
<p><b>Edit &gt; Find occurrences…</b> (Ctrl+F) opens the Search window. The selected text is taken automatically.</p>
<ul>
<li>The search covers the <b>three tabs</b>. Results are grouped by tab, with their count.</li>
<li>The field is a <b>drop-down list</b>: the arrow shows the last 20 searches of the session (most recent at the top);
choosing one runs it again.</li>
<li><b>Sequence</b>: searching <code>0T</code> also finds all its steps. Results are sorted by step: <code>0T</code>, then
the lines of <code>0T1</code>, then those of <code>0T2</code>, <code>0T3</code>… Each step has a title band with its number
of occurrences (<code>0T1 (3)</code>), also printed. A line that names two steps appears under each.</li>
<li>Columns: <b>Line</b>, <b>Use</b> (<b>D</b> declaration, <b>R</b> read, <b>W</b> written, <b>C</b> comment; full name in
the tooltip) and <b>Text</b>.</li>
<li><b>Double-click</b> on a result: jumps to the line in the editor.</li>
<li>The window is <b>floating</b>. A double-click on its top bar stretches it to the full height of the screen (the width
does not change); a second double-click restores its size. To dock it in the main window, drag it onto an edge.</li>
<li>The <b>Print</b> button (right) prints the result list.</li>
</ul>
<p><b>Whole equations</b> (ticked by default): each program <b>statement</b> where the variable appears is shown in full, on
several lines as in the editor (same font, same indents).</p>
<ul>
<li>Each statement has a <b>uniform background</b> (white and grey in turn) to tell it from its neighbours.</li>
<li>Lines containing the variable are in colour, with their letter (D / R / W). The searched value is in bold. Other lines
are grey.</li>
<li>The tooltip gives the statement in short form “conditions ⇒ actions”.</li>
<li>A double-click on any line selects the variable in the editor.</li>
<li>Hovering over a variable shows its declaration, as in the editor.</li>
</ul>
<p>Unticked: one result line per occurrence.</p>
<!--img:search-->
<p><b>Options:</b></p>
<ul>
<li><b>Whole word</b>: “SMA1” does not find “SMA11”.</li>
<li><b>Match case</b>: upper and lower case are distinguished.</li>
<li>The search field accepts <b>upper case</b> only: what is typed (or taken from a selection) is turned to upper case.
Without "Match case", the search also finds text written in lower case.</li>
<li><b>Outside comments</b>: hides comment lines (grey).</li>
</ul>
<h3>2) Cross references</h3>
<p>Each result carries its type of use. The total per type is shown under the input field.</p>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Marker</th><th>Use</th></tr>
<tr><td><b>[Decl.]</b> (green)</td><td>Declaration of the variable</td></tr>
<tr><td><b>[Read]</b></td><td>Variable used in a condition</td></tr>
<tr><td><b>[Written]</b> (red)</td><td>Variable driven by an action</td></tr>
<tr><td><b>[Expr.]</b> (blue)</td><td>Variable read in an action expression (calculation)</td></tr>
<tr><td><b>[Comm.]</b> (grey)</td><td>Variable quoted in a comment</td></tr>
</table>
<p>The <b>Use</b> list filters on one type.<br>
<b>Example:</b> “Written” on <code>YV12</code> → all the statements that drive this output.</p>
<p>The <b>References</b> button of the <a href="#mnemonics">mnemonics table</a> runs this search on the chosen
variable.</p>
<h3>3) Find / Replace</h3>
<p><b>Edit &gt; Find / Replace…</b> (Ctrl+H) opens a small window, which stays open while you work.</p>
<!--img:replace-->
<ul>
<li><b>Next</b>: selects the next occurrence.</li>
<li><b>Replace</b>: replaces the selected occurrence and moves to the next one.</li>
<li><b>Replace all</b>: replaces all occurrences at once.</li>
<li><b>Whole variable</b> (ticked by default): “SA1” changes neither “SA11” nor “SA1:0”.</li>
<li><b>Ignore comment lines</b>: comments stay untouched.</li>
<li><b>Scope</b>: current tab or three tabs.</li>
</ul>
<p>Replacing requires <a href="#edit">Edit mode</a>. A “Replace all” is undone with a single Ctrl+Z per tab.</p>
"""),
    ("assist", "Tooltips, autocomplete and watching", r"""
<h3>1) Tooltips and Ctrl+click</h3>
<ul>
<li>Hovering over a variable: its <b>description</b>, taken from the declarations. If that comment quotes other declared
variables (example: “COPY SQ14”), their address and description are added (“↳” line).</li>
<li>Hovering over a step: <code>1T5</code> → “step 5 of grafcet 1T”, with the description of the sequence.</li>
<li><b>Ctrl+click</b> on a variable or a sequence: jumps to its declaration.</li>
</ul>
<h3>2) Autocomplete</h3>
<p>In <a href="#edit">Edit mode</a>, declared variables are offered from 2 characters, with their comment.</p>
<p><b>Example:</b> <code>SQ</code> → “SQ12 – arm low position”. Enter or double-click inserts the name only.</p>
<ul>
<li><b>Ctrl+Space</b>: shows the list at once.</li>
<li>No suggestion inside a comment.</li>
<li>Can be disabled in <a href="#settings">Settings &gt; Display</a>.</li>
</ul>
<h3>3) Help for writing statements</h3>
<p>Two options in <a href="#settings">Settings</a> (Display tab):</p>
<ul>
<li><b>Variable comment</b>: after an action on a declared variable (example: “⇥YV12”), the <b>Enter</b> key adds
“⇥ comment” from its declaration. Enter a second time: new line.</li>
<li><b>Automatic spaces</b>: typing <code>&amp;</code> or <code>#</code> in a condition adds a space on each side.
<b>Example:</b> <code>1T1&amp;B</code> becomes <code>1T1 &amp; B</code>. Existing text is not changed.</li>
</ul>
<h3>4) Watching variables</h3>
<p><b>Double-click</b> on a variable: it is coloured everywhere, in the three tabs and the Original pane.</p>
<ul>
<li>Up to <b>10 variables</b> at once, each with its own colour, kept while it is watched.</li>
<li>Beyond 10, the oldest one is replaced.</li>
<li>New double-click: the variable is no longer watched.</li>
</ul>
<!--img:watch-->
<p>The list is shown in the <a href="#r255">status bar</a>; a click clears it. <b>View &gt; Clear watched variables</b>
does the same. The right-click menu also offers “Watch / Stop watching”.</p>
<p><b>Caution:</b> “SA1” and “SA1:0” are two different variables.</p>
"""),
    ("context", "Right-click and bookmarks", r"""
<h3>1) Right-click in the code</h3>
<!--img:context-->
<ul>
<li>Undo / Redo, Cut / Copy / Paste, Select all (Cut and Paste in Edit mode only).</li>
<li>On a variable: <b>go to declaration</b>, <b>references</b> (<a href="#search">occurrence search</a>), <b>highlight in
grafcets</b>, <b>watch</b>, copy the name.</li>
<li>On a step <code>1T5</code>: <b>show grafcet 1T</b>.</li>
</ul>
<h3>2) Right-click in a grafcet</h3>
<ul>
<li>On a step, a transition or an action: go to the program line, highlight the variable, its references, its
declaration, copy the text. With several variables: one submenu per variable.</li>
<li>On a step, in <a href="#edit">Edit mode</a>: <b>Add a step comment…</b> (or <b>Edit…</b>). The text is written to
the program on a <code>/ 3T20 : text</code> line, just before the first statement quoting the step, and is shown at the
top of the action box. An empty text removes the comment; Ctrl+Z undoes it.</li>
<li>On the background: fit, actual size, refresh, print, export to PDF.</li>
</ul>
<p>See <a href="#grafcets">Grafcets</a>.</p>
<h3>3) Bookmarks</h3>
<p><b>Purpose:</b> return quickly to several places in the program during an analysis.</p>
<ul>
<li><b>Ctrl+F2</b>: sets or removes a bookmark on the current line. A click in the margin (right of the line numbers) does
the same.</li>
<li><b>F2</b> / <b>Shift+F2</b>: next / previous bookmark. The ◀ ▶ buttons appear in the toolbar once a bookmark is
set.</li>
<li><b>Edit &gt; Clear all bookmarks</b>.</li>
</ul>
"""),
]

_EDIT_EN = [
    ("edit", "Editing and saving", r"""
<h3>1) Edit mode</h3>
<p><b>Ctrl+E</b> or the pencil in the toolbar. Outside this mode, the text is <b>read-only</b>.</p>
<p>In Edit mode, the background turns cream. Added or changed lines turn green.</p>
<!--img:edit-->
<p><b>Network file</b> (J: drive, <code>\\server\…</code> path): the pencil is <b>grey</b> and locked; a message explains
why on click. The same applies in the PL/M editor and the viewer. To edit the file, copy it to C: or a USB stick.</p>
<h3>2) Saving</h3>
<p><b>Ctrl+S</b>, in Edit mode. After leaving Edit mode, Save stays available as long as there are unsaved
changes.</p>
<p>Before saving, a message is shown in the following cases:</p>
<ul>
<li>the file has been <b>changed on disk</b> by someone else since it was opened;</li>
<li><b>R255 has not changed</b> although the file was edited (option);</li>
<li>the <a href="#check">code check</a> still reports <b>problems</b> (option, off by default).</li>
</ul>
<p><b>Save as…</b> (Ctrl+Shift+S, File menu): writes the program under another name or in another folder (same
encoding), then opens it instead of the original, which is not changed. This is how to make a working copy of a network
file. The "R255 unchanged" and "problems" messages are shown as for Save; no archive and no R255 increment. MTC Notepad
refuses to save on a network drive.</p>
<h3>3) Archive of the old version</h3>
<p>Depending on <a href="#settings">Settings &gt; Files</a> (ask, always or never), the old version is copied before
saving. The archive name uses the R255 value of the <b>old</b> version.</p>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>R255 of the old version</th><th>Archive name</th></tr>
<tr><td><code>181026.001</code> (DDMMYY.NNN)</td><td><code>OriginalName_181026.001.mtc</code>. If this file already
exists, three choices: replace it, save without archiving, or cancel.</td></tr>
<tr><td><code>181026</code> (DDMMYY)</td><td><code>OriginalName_181026.000.mtc</code>, then <code>.001</code>,
<code>.002</code>… if the name already exists</td></tr>
</table>
<p>After saving: <a href="#open">Send to V30_root</a>, then <a href="#compile">Compile</a>.</p>
"""),
    ("markers", "DECLARATIONS and outline markers", r"""
<p>Three toolbar buttons insert standard comments. They are active in <a href="#edit">Edit mode</a>.</p>
<!--img:markers-->
<h3>1) D: DECLARATIONS marker</h3>
<p>Inserts <code>/ ***** DECLARATIONS *****</code> before the current line of the History tab, after confirmation.</p>
<p><b>Result:</b> on saving, the file is reloaded and the declarations move to their own <a href="#tabs">tab</a>.</p>
<h3>2) R: outline title (Ctrl+Shift+B)</h3>
<p>In the Program tab:</p>
<ul>
<li>if the cursor line is a comment, it is put into the format
<code>/*****&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;TITLE&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;*****</code>.
An old title <code>/ ***** TITLE *****</code> is rewritten; it is still recognised in the outline;</li>
<li>otherwise, a “NEW SECTION” marker is inserted above, with its text selected, ready to be replaced.</li>
</ul>
<p>The title appears in the <a href="#outline">program outline</a>.</p>
<h3>3) r: outline subtitle (Ctrl+Alt+B)</h3>
<p>Same principle, in the format <code>/ ----- Title -----</code>. In the outline, the subtitle is shown in grey, smaller,
under the R title before it. A marker of the other level is converted.</p>
"""),
    ("recovery", "Recovery copies", r"""
<p><b>Purpose:</b> not to lose work in progress after a sudden stop (power cut, crash).</p>
<p>Every minute, unsaved changes are copied to the personal folder <code>%LOCALAPPDATA%\MTCNotepad</code>.</p>
<ul>
<li>One copy per window: several windows, or several users running the program from the network, do not interfere.</li>
<li>After a sudden stop, <b>restoring</b> the changes is offered at the next start.</li>
<li>The copy is deleted on saving or on a normal close.</li>
<li>The computer name is part of the copy names: a user logged on two PCs never sees the copies of the other one.</li>
</ul>
<p>The settings (<code>mtc_notepad.ini</code>) and the error log are in the same folder.</p>
"""),
]

_ANALYSE_EN = [
    ("check", "Code check", r"""
<p>The code is analysed about one second after the last keystroke.</p>
<p><b>Purpose:</b> detect, before compiling and loading, a statement that the controller will not execute as
intended.</p>
<!--img:check-->
<h3>1) Where to see the anomalies</h3>
<ul>
<li><b>Wavy underline</b>: <span style="color:#D32F2F"><b>red</b></span> for an error,
<span style="color:#B07800"><b>orange</b></span> for a warning, blue dots for information.</li>
<li><b>Status bar counter</b> (✖ 2 ⚠ 3, or ✔ No problem): a click opens the list.</li>
<li><b>Problems</b> panel (F8): one line per anomaly; a <b>double-click</b> goes to the code line. <b>Refresh</b> (or F5)
runs the check again.</li>
</ul>
<h3>2) The three levels</h3>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Level</th><th>Examples</th></tr>
<tr><td><b>Errors</b> (✖)<br>wrong writing</td><td>
<ul>
<li>missing operator or operand, condition ending with an operator, condition without action;</li>
<li>extra or unclosed bracket;</li>
<li>duplicate declaration, <b>two variables at the same</b> input or output <b>address</b> (example: 132/BI/01; NM
addresses may have two names);</li>
<li>step reset to 0, input driven by the program, two timed inputs in one condition;</li>
<li>invalid restrictor, wrong associated flag;</li>
<li><b>wrong routine call</b> (routine not declared, arguments different from the <code>USER:</code> declaration);</li>
<li>index out of range (R, L, E: 0-999; SA: 0-99; DT: 0-255).</li>
</ul></td></tr>
<tr><td><b>Warnings</b> (⚠)<br>doubtful operation</td><td>
<ul>
<li>undeclared variable or sequence, undetermined variable type;</li>
<li>step tested but never activated;</li>
<li>R255 missing or badly formatted;</li>
<li>unexpected character in a condition, comment without tab, number of <code>//</code> separators other than 3;</li>
<li><b>condition without an active variable</b>: it is never evaluated;</li>
<li><b>timer started but never tested</b>, <code>LT</code> tested although the timer is never loaded;</li>
<li><b>condition requiring two steps of the same sequence</b>: never true, only one step is active at a time;</li>
<li>statement activating two steps of the same sequence;</li>
<li><b>blocked sequence</b>: step without an outgoing transition, and no forcing to restart the sequence;</li>
<li><b>double space in the code</b> (condition, action, declared name): a single space is expected between two items.
<code>/</code> comments, labels between apostrophes and the text after the action are not checked.</li>
</ul></td></tr>
<tr><td><b>Information</b> (ℹ)<br>leads to examine</td><td>
<ul>
<li>variable <b>declared but never used</b> (except LIBRE or RESERVE descriptions, declarations without description,
system flags L0 to L12 and L25);</li>
<li>L flag never read or never written;</li>
<li>output set to 1 but never reset to 0.</li>
</ul>These are not errors.</td></tr>
</table>
<h3>3) Series-specific checks</h3>
<p>The controller series (MTC80, MTC86 or MTC90) is deduced from the program folder (<code>…\mtc80\…</code>,
<code>…\mtc86\…</code>, <code>…\mtc90\…</code>). Extra checks apply:</p>
<ul>
<li><b>MTC80</b>: statements accepted by the MTC86 but not by the MTC80 (negation of a step <code>\1T5</code> or of a
bracket, comparison in a condition, decimal value, multiplication / division, <code>CALLI_</code> / <code>CALLA_</code>
routine call…) — see <a href="#mtc8086-diff">MTC80 and MTC86: differences</a>;</li>
<li><b>Controller limits</b> (warning): number of declarations, sequences, steps, SA, flags, boards…; step beyond 99
(error);</li>
<li><b>MTC90</b>: input / output board or index that does not exist on this model — see
<a href="#mtc90-wiring">Wiring</a>.</li>
</ul>
<h3>4) Settings</h3>
<p><a href="#settings">Settings &gt; Code check</a>:</p>
<ul>
<li>enable the check;</li>
<li>message on saving if problems remain;</li>
<li>show information;</li>
<li><b>words never to report</b> (names known to the compiler but never declared…). Wildcards accepted: <code>R2*</code>
ignores R200, R201…</li>
</ul>
<p>The meaning of each message is explained in <a href="#mtc-diag">Code check messages</a>.</p>
"""),
    ("gme", "GME programs", r"""
<p><b>GME</b> systems (GME II "GME2" and GME II+ "GME2+") are programmed in the MTC language. MTC Notepad opens, edits
and checks their programs like those of MTC80, MTC86 and MTC90.</p>
<h3>1) How MTC Notepad recognises a GME program</h3>
<ul>
<li>The file is stored in a folder whose name starts with <b>GME</b> (<code>D:\GME2</code>,
<code>…\GME2+\GME021\…</code>),</li>
<li>or the program's header comment mentions <b>GME</b> (<code>/GME2+ Programme MTC…</code>) and the program declares
<code>GIO</code> inputs / outputs or <code>MP</code> measurement variables (<code>0/GIO/01</code>,
<code>2/MP/16</code>), or contains an <code>$include</code> line.</li>
</ul>
<p>A program stored in an <code>mtc80</code>, <code>mtc86</code> or <code>mtc90</code> folder is never taken for a
GME.</p>
<h3>2) What changes</h3>
<ul>
<li><b>Separators</b>: <code>//</code> may be followed by a comment (<code>//&nbsp;&nbsp;&nbsp;/ PROGRAM
BEGINNING</code>); the three tabs are filled correctly.</li>
<li><b>Declaration file</b>: the line <code>$include GME021B.DEC</code> calls a second file, looked for in the program
folder. Its variables and routines are known to the check. If it cannot be found, the <code>$include</code> line is
underlined.</li>
<li>That file (<code>.DEC</code>, <code>.FRA</code>…) can also be opened on its own to be edited ("All files" filter);
it is then checked as a list of declarations, without separators or R255.</li>
<li><b>Routines</b>: a routine declared with <code>USER:ASSIGNMEASJOB(S,N;L)</code> is called without the prefix:
<code>ASSIGNMEASJOB('MJobA',0;L45)</code>. The number and type of the arguments are checked; a comma is accepted in place
of the semicolon, as the GME compiler does.</li>
<li><b>Calculations</b>: the functions <code>ABS</code> and <code>SIN</code> are recognised.</li>
<li><b>Inputs / outputs</b>: their addresses look like <code>0/GIO/01</code>. The mnemonics table shows them in the
Address column, with the name next to it, like <code>BI</code> / <code>BO</code>.</li>
<li><b>Revision</b>: on a GME the revision is not always in R255. MTC Notepad takes the first declared
<code>Rnnn</code> register whose comment contains "date" and "compilation", "programme" or "version"
(<code>R199&nbsp;&nbsp;'date dernière compilation</code>, <code>R240&nbsp;&nbsp;'Date du programme</code>); R255 if
none matches. That register replaces R255 everywhere: status bar, check, saving (unchanged revision, automatic
increment, archives), change report, title blocks.</li>
</ul>
<h3>3) Compilation</h3>
<p>A GME program is compiled <b>on the machine</b>: menu 4.4 MTC control, F6 Compile, F7 Load, F8 Start MTC. MTC
Notepad does not compile it: the Tools menu does not offer "Compile…".</p>
<p>The machine and product setting files (<code>MACHINES\M0000000.SET</code>,
<code>PRODUCTS\…\P0000000.SET</code>) are not read by MTC Notepad.</p>
"""),
    ("mnemonics", "Mnemonics table", r"""
<p><b>View &gt; Mnemonics table</b> (Ctrl+Shift+M, <b>Mnemonics</b> button): all declared variables, <b>sorted by
address</b> (32/BI/09, 136/BO/30…), then variables without an address (R, L, E, sequences…) by name.</p>
<p><b>Purpose:</b> have the list of inputs / outputs and internal variables in front of you, as on an electrical
drawing.</p>
<!--img:mnemonics-->
<h3>1) Reading the table</h3>
<ul>
<li>Columns: address, name, type, restrictors, comment, <b>R</b> (number of reads: condition or expression), <b>W</b>
(number of writes: action; empty for BI inputs), <b>Connection</b>.</li>
<li>A declaration with several names (<code>DT8/LT8</code>) fits on one line.</li>
<li>The address is shown only for <b>BI</b> inputs and <b>BO</b> outputs.</li>
<li>Variables <b>never used</b> in the program are greyed out.</li>
<li>Sorting by name is natural: DT2 before DT10.</li>
<li><b>Free addresses</b>: inserts, in grey, the undeclared BI / BO addresses of each board, from <b>/00</b> to the
end of the board: <b>/31</b> on MTC80 / MTC86 (32 I/O), <b>/23</b> on MTC90 (24 I/O); unknown series: end of the
started group of 8. <br><b>Example (MTC86):</b> 32/BI/05 and 32/BI/08 declared → 32/BI/00 to 04, 06, 07 and 09 to 31.
Useful to find a spare input or output.</li>
<li><b>Separators</b>: shows the declarations in program order, with the titles of the declarations part. Free
addresses are shown too, at their place in their board.</li>
</ul>
<h3>2) Connection</h3>
<p>The <b>Connection</b> column shows where each input / output is connected:</p>
<ul>
<li><b>MTC90</b>: terminal block and terminal. <b>Example:</b> <code>1/BI/09</code> → terminal block X2, terminal 3.</li>
<li><b>MTC80 / MTC86</b>: board, index and input zone. Each zone of 8 inputs is set to switch or NAMUR by jumper.</li>
</ul>
<p>This column is also in the Excel export.</p>
<h3>3) Filtering and sorting</h3>
<ul>
<li><b>Left buttons</b>: one per type (SA, L, R, E, BI, BO…), with their count. “All” shows everything again.</li>
<li><b>Filter field</b>: several words allowed (name, address, comment).</li>
<li>A click on a header sorts the column. Column widths are remembered.</li>
</ul>
<h3>4) Acting</h3>
<ul>
<li><b>Double-click</b>: goes to the declaration.</li>
<li><b>References</b>: all occurrences of the variable (<a href="#search">cross references</a>).</li>
<li><b>Right-click</b>: copy the name, the comment or the declaration line; references; go to declaration.</li>
<li>In <a href="#edit">Edit mode</a>, the <b>name</b>, <b>address</b> and <b>comment</b> can be edited in the table (click
on the selected cell, or F2). The line is replaced in the editor; Ctrl+Z undoes it.</li>
<li><b>Export Excel</b>: the displayed table (current filter and type) as a print-ready .xlsx. If the <b>separators</b> are shown,
they are kept (bold title on a grey background). <b>Export CSV</b>: the
whole table as text. For a complete workbook: <a href="#dossier">Machine file</a>.</li>
</ul>
<h3>5) Controller menus</h3>
<p><b>View &gt; Controller menus</b>: preview of the controller's display menus, rebuilt from the declarations.</p>
<ul>
<li>A comment line <code>/'POSITIONS'</code> makes a group.</li>
<li>The text between quotes in a declaration's comment is shown next to the value (63 characters at most).</li>
</ul>
<p><b>Use:</b> know in which menu the operator finds a setting. Double-click: go to the declaration.</p>
"""),
    ("readings", "SA / R readings sheet", r"""
<p><b>View &gt; SA / R readings sheet</b> (Ctrl+Shift+R, <b>Readings</b> button): a “<b>Value read</b> / <b>Variable</b> /
<b>Comments</b>” table of all declared SA, then all declared R.</p>
<p><b>Purpose:</b> note the machine settings <b>before</b> working on it, so they can be restored exactly.</p>
<!--img:readings-->
<ul>
<li>The <b>SA</b> and <b>R</b> boxes choose the families shown.</li>
<li>The “Value read” column can be filled in directly in the window.</li>
<li><b>Export Excel</b>: print-ready .xlsx file (repeated header, filter, A4).</li>
<li><b>Copy</b>: to paste directly into Excel. <b>Ctrl+C</b> copies the selected cells; after <b>Ctrl+A</b>, the
whole table with its headings.</li>
</ul>
"""),
    ("ioplans", "BI / BO wiring plans (MTC80/86)", r"""
<p><b>Tools &gt; BI wiring plans (MTC80/86)…</b> and <b>Tools &gt; BO wiring plans (MTC80/86)…</b>: print-ready Excel
workbook built from the program declarations (same layout as the department's “MTC-BI” / “MTC-BO” workbooks,
without macro).</p>
<ul>
<li><b>One sheet per declared board</b> (BI34, 136BO…), in the layout of the “exemple” sheet. Only addresses in the
<code>xx/BI/xx</code>, <code>xxx/BI/xx</code>, <code>xx/BO/xx</code> or <code>xxx/BO/xx</code> format are taken into
account. The connector is drawn in <b>z / b / d</b> columns, pins 32 to 2; each box gives the input or output
number and the <b>name of the variable</b> declared at that address.</li>
<li>A <b>free</b> (undeclared) input or output leaves its box empty. A name too long for its box is written in the
next smaller font size, until it fits (plans and labels).</li>
<li>The <b>Internal / external connection</b> and <b>Cable/Wire</b> columns, the address straps and the DEBOUNCE /
NAMUR settings of input boards are filled in by hand.</li>
<li>BI workbook: <b>Afficheur</b> sheet, one label per input board (8 rows × 4 columns of names: index 0-7, 8-15,
16-23, 24-31), printed at actual size.</li>
<li>MTC80 / MTC86 only: nothing is created for an MTC90 program.</li>
<li>The file is saved on this PC (never on the network).</li>
</ul>
"""),
    ("execmenu", "Exec menu (registers)", r"""
<p>On an MTC fitted with a <b>video terminal</b>, the controller's menu key shows the <b>“MTC-Registers/SA”</b> list
(English exec) or <b>“MTC-REGISTRES/SA”</b> (French exec): the register groups the operator can view or change.</p>
<p>This list is built from the program <b>declarations</b>:</p>
<ul>
<li>a <code>/' TITLE</code> line in the declarations part <b>opens</b> a group;</li>
<li>a <code>/''</code> line <b>closes</b> it.</li>
</ul>
<h3>1) Showing the exec screen</h3>
<p><b>Exec</b> toolbar button, or <b>View &gt; Exec screens…</b>: the screen as it will appear on the machine, in a
separate window.</p>
<p><b>Machines concerned:</b> only MTCs with a video terminal (80 × 25). The folder's generation script (.CSD, .BAT) then
loads an <code>EXCVnn</code> exec and/or GEM screens (<code>XGEM…</code>, .P86 files).</p>
<p><b>Machines not concerned:</b> the 80 and 90 series, and some MTC86 (MTC033, MTC459…: tables <code>M512_014</code>,
<code>M522_014</code>, <code>M525_014</code>), which only have a two-line display. The button does not appear for their
programs.</p>
<ul>
<li>Language: that of the exec. <code>EXCV11</code> = English, the others = French.</li>
<li>Top left: the program title (<code>/…/'TITLE</code> line in the history, otherwise the file name).</li>
<li>The screen is built from the open program, unsaved changes included. <b>Refresh</b> reads it again.</li>
</ul>
<h3>2) Menu content</h3>
<p>The window opens on the exec's <b>main menu</b>: MTC-REGISTERS/SA, MTC-SEQUENCES/L-FLAGS, MTC-INPUT/OUTPUT,
DIAGNOSTICS. A click opens a menu; the <b>Main menu</b> button goes back.</p>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Menu</th><th>Content, in order</th></tr>
<tr><td>Registers/SA</td><td>
<ul>
<li>English exec only: “System registers” (the exec's own registers) first;</li>
<li>each group that declares at least one <b>R</b> register, in program order. The title is used <b>as is</b>, leading
space included (hence the one-character shifts seen on the machine);</li>
<li>the <b>SA</b> input groups (order checked on the MTC409 screen);</li>
<li>“REGISTERS NOT IN A GROUP” and “SA-SWITCHES NOT IN A GROUP”, only if some registers or SA are outside any group
(seen on MTC358).</li>
</ul></td></tr>
<tr><td>Sequences/L-flags</td><td>system logic flags, associated flags, groups declaring L flags, sequence groups</td></tr>
<tr><td>Input/Output</td><td>output groups (BO addresses), then input groups (BI)</td></tr>
</table>
<p>19 lines per page; “&lt; MORE &gt;” when the list goes on; page buttons below.</p>
<h3>3) Simulating the station keyboard</h3>
<p>The keyboard is drawn under the screen (clickable keys). The PC keyboard works too.</p>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Key</th><th>Effect</th><th>PC keyboard</th></tr>
<tr><td>↑ ↓</td><td>choose a line</td><td>arrows</td></tr>
<tr><td>← →</td><td>previous / next page</td><td>arrows</td></tr>
<tr><td>EX</td><td>enter the chosen menu or group (list of its variables: name, value, comment)</td><td>Enter</td></tr>
<tr><td>MAIN MENU</td><td>go up one level</td><td>Esc</td></tr>
<tr><td>SA, L, R, E, T + number + SEND</td><td>go to the variable (number written bottom left)</td><td>Enter</td></tr>
<tr><td>digits + SEND on a variable</td><td>simulates entering a value. <b>Nothing is written</b>, neither to the
controller nor to the program</td><td>Enter</td></tr>
<tr><td>CORRECTION</td><td>erases the last digit</td><td>Backspace</td></tr>
<tr><td>PANEL, PRODUCTION/MTC MODE</td><td>open the GEM screens</td><td></td></tr>
</table>
<p>FUNCTION 1 to 3 are not used. A key with no effect shows “E020 Invalid key in keyboard input”, as on the controller.</p>
<h3>4) Remarks and links with the program</h3>
<ul>
<li>A click on an entry goes to the group title in the Declarations tab. The tooltip lists its registers.</li>
<li>On the right, the remarks: title too long for the screen, empty group (it appears nowhere), register declared outside
any group.</li>
</ul>
<h3>5) /' lines in the editor</h3>
<p>A <code>/'</code> line is not just a comment: <b>the exec reads it</b> to build its menus.</p>
<ul>
<li>It is coloured <b>bold orange</b>, not green like a comment.</li>
<li><b>Tooltip</b>: position of the group in the menu (page, line, number of registers), or “does not appear in the
menu”.</li>
<li><b>Ctrl+click</b>: opens the exec menu on this group.</li>
<li><b>Program outline</b>, “/' lines” section: all the <code>/'</code> lines of the file, in order, with the number of
registers of each group. A click goes there.</li>
<li>The <b>R</b> and <b>r</b> buttons never turn a <code>/'</code> line into an outline marker: the group would disappear
from the menu.</li>
<li>The check reports: group not closed by <code>/''</code>, empty group, title too long, <code>/'</code> placed in the
program part (probably not read by the exec), registers outside any group.</li>
</ul>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Good to know</b>: so that a new setting
is easy to find on the machine, declare the register in the matching group, or create a <code>/' TITLE</code> …
<code>/''</code> group with a short, clear title.</td></tr></table>
"""),
    ("outline", "Program outline", r"""
<p><b>View &gt; Program outline</b> (Ctrl+Shift+O): a panel on the left that summarises the program.</p>
<p><b>Purpose:</b> find your way in a program of several thousand lines. A click on an entry jumps to the line. The
outline follows the changes.</p>
<!--img:outline-->
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Section</th><th>Content</th></tr>
<tr><td><b>Sequences</b></td><td>Each declared sequence, with its description and number of steps</td></tr>
<tr><td><b>Routines</b></td><td>The declared user routines (<code>USER:</code>)</td></tr>
<tr><td><b>Sections</b></td><td>The <code>/ ***** TITLE *****</code> titles (preceded by “*”) and, below them in grey,
their <code>/ ----- Title -----</code> subtitles</td></tr>
<tr><td><b>/' lines</b></td><td>The group titles read by the exec — see <a href="#execmenu">Exec menu</a></td></tr>
</table>
<p>To structure a program, create these titles with the <b>R</b> and <b>r</b> buttons:
<a href="#markers">DECLARATIONS and outline markers</a>.</p>
"""),
    ("grafcets", "Grafcets", r"""
<p><b>View &gt; Show grafcets</b> (F9, or <b>Grafcets</b> button) draws each sequence in GRAFCET notation, rebuilt from
the program statements.</p>
<ul>
<li><b>Step 0</b> = initial step (double square), active at power-on. It is drawn <b>at the top</b> when it is the
start step (a transition leaves it). When nothing leaves it and the sequence is started by a forcing (subroutine,
single cycle), step 0 is an <b>end step</b>: it is drawn where the cycle ends, usually at the bottom.</li>
<li><b>Transitions</b> = horizontal bars, with their receptivity (passing condition).</li>
<li><b>Actions</b> = box to the right of the step.</li>
</ul>
<p>For reading an MTC grafcet, see <a href="#mtc-seq">Sequences and steps</a>.</p>
<!--img:grafcets-->
<h3>1) Navigating</h3>
<ul>
<li><b>Sequence buttons</b> (left): a click shows the grafcet. ◀ ▶: previous / next sequence.</li>
<li><b>Wheel</b>: scroll up and down. <b>Ctrl+wheel</b>: zoom under the pointer. <b>Shift+wheel</b>: scroll left and
right. <b>Drag</b>: move. The overview
at the bottom right shows the visible area. <b>Fit</b>: window width.</li>
<li>Hovering over a step: its description. Hovering over a bar: its full receptivity.</li>
<li><b>Double-click</b>: the matching program line.</li>
</ul>
<h3>2) Reading the transitions</h3>
<ul>
<li><b>Conditions</b> (box ticked): the receptivity is written next to each bar, “=1” if it is always true.</li>
<li>It is written <b>without the source step</b>, already drawn above the bar.<br>
<b>Example:</b> <code>4T1 &amp; \SQA9</code> is written <code>\SQA9</code>. The full text stays in the tooltip.</li>
<li>A transition written in several statements shows each condition, separated by “— or —”.</li>
<li><b>Conditions on one line</b>: each condition without line breaks (otherwise about 40 characters per line).</li>
<li>Hovering over a variable of a condition shows the comment of its declaration.</li>
</ul>
<h3>3) Reading the actions</h3>
<ul>
<li>A step's box holds the statements whose condition quotes the step. A conditional action is written “condition ⇒
action”. The <b>Actions</b> box hides them.</li>
<li>Colours: <b style='color:#1B5E20'>green</b> = set to 1, <b style='color:#B71C1C'>red</b> = reset to 0,
<b style='color:#0D47A1'>blue</b> = calculation, timer, call (option in <b>Settings &gt; Grafcets</b>).</li>
<li>An action whose condition quotes several steps in OR is repeated on each of these steps.</li>
<li>An action that depends only on <b>inactive</b> steps (<code>\1T0 &amp; …</code>) is listed in the <b>Outside steps</b>
box, under the grafcet.</li>
<li><b>↪ 5T</b>: the step starts sequence 5T and waits for its return to 5T0 (subroutine). A click shows 5T.</li>
</ul>
<h3>4) Divergences, returns, forcing</h3>
<ul>
<li><b>OR divergence</b>: transitions leaving the same step are side by side under a line. The normal path is in the
centre, returns (in blue) on the outside.</li>
<li><b>Jump labels</b> (ticked by default): long returns are replaced by “↑ 3T0” / “↓ 3T2”. Short returns (1 or 2 steps)
stay drawn.</li>
<li><b>Forcing</b> (step activated without a source step): <code>↯ Forcing</code> above the step, a purple bar, and next
to it the conditions of each forcing, one per line. If a transition already reaches the step from above, the forcing is a
separate branch, on the left, joining the line just above the step (OR convergence); its bar is level with the transition's bar.</li>
</ul>
<h3>5) Spotting anomalies</h3>
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>Step colour</th><th>Meaning</th></tr>
<tr><td><b>Orange</b></td><td>step unreachable from step 0</td></tr>
<tr><td><b>Red</b></td><td>step without an outgoing transition (blocked sequence)</td></tr>
<tr><td><b>Yellow</b></td><td>step never activated</td></tr>
</table>
<h3>6) Links between sequences</h3>
<ul>
<li><code>⇄ 19T0</code>: the condition depends on a step of another sequence.</li>
<li><code>→ 19T1</code>: the statement activates a step of another sequence.</li>
<li><b>Links</b> button: which step sets a flag awaited by another sequence, which transition waits for a step of another
sequence, which subroutines are called. Double-click: shows the waiting sequence.</li>
<li>A transition's tooltip says who sets the flags it waits for. A step's tooltip says which transitions wait for what it
sets.</li>
</ul>
<h3>7) Finding a variable</h3>
<p><b>Variable</b> field (Ctrl+F), one or more names: <code>SQ12</code>, <code>L5, 1T3</code>.</p>
<ul>
<li>Transitions, actions and steps using them are highlighted in orange, in all sequences.</li>
<li>The buttons of the sequences concerned are circled in orange, with “● n”.</li>
<li>A click on a variable in the drawing does the same; a second click clears it.</li>
</ul>
<h3>8) Printing, exporting</h3>
<ul>
<li><b>Print…</b>: the displayed sequence or all grafcets, chosen in the print dialog; same layout as the PDF.</li>
<li><b>Export PDF</b>: one page per sequence, with a title block (controller, grafcet, declaration, R255, date, page).</li>
<li><b>Refresh</b>: reads the program from the editor again.</li>
</ul>
<p><b>Layout:</b> two consecutive steps without divergence are on the same axis. A link has at most two bends; a bar is
never on a bend; a crossing is drawn with a small bridge. Long links to the same step join as early as possible (one line
instead of parallel lines).</p>
"""),
    ("compare", "Comparing with another version", r"""
<h3>1) Changes in progress</h3>
<p>Lines <b>added or changed</b> since opening are in <b>green</b>. The minimap marks them.</p>
<p><b>F7 / Shift+F7</b>: next / previous change.</p>
<h3>2) Showing the original</h3>
<p><b>Compare</b> button, or View menu: the version on disk is shown in a pane on the right. The first time in
a session, two bubbles are shown briefly in the middle of the panes: “Drag a program here to open” on the left, “Drag a program here to compare” on
the right.</p>
<!--img:compare-->
<ul>
<li>Changed or deleted lines: pale red. A green line shows where lines were added.</li>
<li>Grey filler lines align the two panes. They are never written to the file. Scrolling is synchronised.</li>
<li>A click on a line highlights the matching line of the other pane in yellow.</li>
<li>Each program uses <b>its own declarations</b>: in the right pane, a variable's tooltip, <b>Ctrl+click</b> and the
right-click menu ("Go to declaration", "Copy declaration") give the declaration of the compared program, and Ctrl+click
jumps to it in the right pane.</li>
<li>Right of the tabs: “n / N” counter; <b>≠</b> button (only changed lines, with 2 lines of context); <b>▲ ▼</b>
(previous / next change).</li>
</ul>
<h3>3) Comparing with another file</h3>
<p><b>View &gt; Compare with another file…</b> (Ctrl+Shift+D).</p>
<p><b>Examples:</b> an old version, an archive, the program of an identical machine.</p>
<ul>
<li>The file is shown in the right pane. The status bar gives the number of different lines per tab.</li>
<li><b>Back to comparison with disk</b>, or the pane's cross: back to normal mode.</li>
<li>Shortcut: with the original shown, <b>drag a program onto the right pane</b> to compare it. While dragging, a small
bubble shows the action: <b>Compare</b> over the right pane, <b>Open</b> over the left pane (the program then replaces the
working document).</li>
</ul>
<p><b>Caution:</b> after saving, the reference version becomes the new version; the green areas disappear. To keep a
record of the changes, print the <a href="#report">test sheet</a> <b>before</b> saving.</p>
"""),
]

_PRINT_EN = [
    ("print", "Printing and PDF export", r"""
<p><b>File &gt; Print…</b> (Ctrl+P) and <b>File &gt; Export to PDF…</b> print the whole program: history, declarations,
program.</p>
<ul>
<li>Printed as <b>text</b>: sharp at any zoom, selectable in the PDF.</li>
<li><b>Line numbers</b> and <b>comments in green</b>. On a black-and-white printer, everything is black.</li>
<li><b>Title block</b> at the bottom of each page: controller, R255 revision, date, page number.</li>
</ul>
<p>Grafcets are exported from their window (<a href="#grafcets">Grafcets &gt; Export</a>). To produce everything at once:
<a href="#dossier">Machine file</a>.</p>
"""),
    ("dossier", "Machine file", r"""
<p><b>File &gt; Machine file…</b> generates the machine documentation in one go, in the chosen folder.</p>
<p><b>Purpose:</b> build or update the machine's paper file after a job.</p>
<p>Tick the items you need, then choose the folder.</p>
<!--img:dossier-->
<table border="1" cellspacing="0" cellpadding="4" width="100%">
<tr><th>File</th><th>Content</th></tr>
<tr><td><code>&lt;controller&gt;_dossier_machine.xlsx</code></td><td>Print-ready sheets:
<ul>
<li><i>Inputs-Outputs</i>: per board, with free addresses;</li>
<li><i>Mnemonics</i>: with the number of reads and writes of each variable;</li>
<li><i>SA-R readings</i>;</li>
<li><i>Anomalies</i>: the content of the Problems panel.</li>
</ul></td></tr>
<tr><td><code>&lt;controller&gt;_programme.pdf</code></td><td>The program, as with <a href="#print">Export to PDF</a></td></tr>
<tr><td><code>&lt;controller&gt;_grafcets.pdf</code></td><td>One page per sequence, with a title block</td></tr>
</table>
"""),
    ("report", "Test sheet (change report)", r"""
<p><b>View &gt; Change report…</b> (or <b>Report</b> button, visible while a change is in progress) prepares the <b>test
sheet</b>.</p>
<p><b>Purpose:</b> test each change, one by one, before putting the machine back into production, and keep a signed
record.</p>
<!--img:report-->
<h3>1) Content of the sheet</h3>
<ul>
<li><b>Title block</b>: controller, reference version, R255 revision, date, tester, signature.</li>
<li><b>Program</b>: each changed statement, original and changed side by side (line numbers, sequence concerned).
<ul>
<li>The statement is shown <b>in full</b>: changed lines in bold, rest of the statement in grey.</li>
<li>Below, a <b>declarations table</b> of the variables quoted, to make reading easier.</li>
<li>A “Test to perform / result” area and OK / NOK boxes.</li>
</ul></li>
<li>Changed <b>declarations</b>, then an observations area.</li>
</ul>
<h3>2) Reference version</h3>
<p>By default: the version saved on disk. With no change in progress, the earlier version is asked for (in the file's
folder, where the archives are). <b>Other version…</b> lets you choose another one.</p>
<h3>3) Output</h3>
<p><b>Print</b>, <b>Export to PDF</b> (A4 landscape) or <b>Export to Excel</b>.</p>
<p>The sheet writes nothing to the program history: write the history yourself.</p>
"""),
]

_SETUP_EN = [
    ("settings", "Settings", r"""
<p><b>Edit &gt; Settings…</b>: six tabs.</p>
<ul>
<li><b>Apply</b>: applies without closing the window.</li>
<li><b>Defaults</b>: restores the original settings, except the language, the working folder, the update source and the
words excluded from the check.</li>
<li>A change of language applies at the next start.</li>
</ul>
<h3>1) Display</h3>
<!--img:settings_display-->
<p>Language, font and size, visible spaces and tabs, word wrap, minimap, current line, autocomplete, text under toolbar
icons.</p>
<ul>
<li><b>Action writing help</b>: after an action on a declared variable (<code>⇥YV12</code>), <b>Enter</b> adds
<code>⇥ comment</code> from its declaration. Enter a second time: new line.</li>
<li><b>Automatic spaces</b>: typing <code>&amp;</code> or <code>#</code> in a condition adds a space on each side.
<b>Example:</b> <code>1T1&amp;B</code> becomes <code>1T1 &amp; B</code>. Existing text is not changed.</li>
</ul>
<h3>2) Comparison</h3>
<!--img:settings_compare-->
<p>Synchronised scrolling, highlighting of the matching line, alignment of the two panes; double-click watching and its
10 colours.</p>
<h3>3) Grafcets</h3>
<!--img:settings_grafcets-->
<p>Display of passing conditions, on one or several lines (preview); action colours.</p>
<h3>4) Files</h3>
<!--img:settings_files-->
<p>Archiving of the old version, message if R255 has not changed, working folder and workspace, discreet notifications,
Send to V30_root button, opening by number and search folders, .mtc file association, electrical drawings folder,
confirmation messages.</p>
<h3>5) Code check</h3>
<!--img:settings_check-->
<p>Continuous check, message on saving, consistency information, words never to report — see
<a href="#check">Code check</a>.</p>
<h3>6) Updates</h3>
<!--img:settings_update-->
<p>Location of the <code>latest.txt</code> file and check at start-up — see <a href="#update">Updates</a>.</p>
"""),
    ("update", "Updates", r"""
<p><b>About &gt; Check for updates…</b> reads the <code>latest.txt</code> file, located in the folder or at the address
set in <a href="#settings">Settings &gt; Updates</a>.</p>
<p>Default location: <code>J:\DGBB\Methodes\Automatismes\Program\BDAutom\MTCNotepad</code>.</p>
<p>The file holds three lines: <code>version=</code>, <code>url=</code>, <code>notes=</code>.</p>
<ul>
<li>An automatic check at start-up can be enabled.</li>
<li>If a newer version exists, <b>Open location</b> shows the folder of the new version.</li>
<li>Version history: <b>About &gt; Version history…</b>.</li>
</ul>
"""),
    ("keys", "Keyboard shortcuts", r"""
<h3>1) File and editing</h3>
""" + _T + r"""
<tr><td><b>Ctrl+O</b></td><td>Open</td><td><b>Ctrl+S</b></td><td>Save</td></tr>
<tr><td><b>Ctrl+Shift+S</b></td><td>Save as</td><td></td><td></td></tr>
<tr><td><b>Ctrl+W</b></td><td>Close the file</td><td><b>Ctrl+P</b></td><td>Print</td></tr>
<tr><td><b>Ctrl+E</b></td><td>Edit mode</td><td><b>Ctrl+Z / Ctrl+Y</b></td><td>Undo / Redo</td></tr>
<tr><td><b>Ctrl+F</b></td><td>Find occurrences</td><td><b>Ctrl+H</b></td><td>Find / Replace</td></tr>
<tr><td><b>Ctrl+Space</b></td><td>Autocomplete</td><td><b>Ctrl+click</b></td><td>Go to declaration</td></tr>
<tr><td><b>Ctrl+Shift+B</b></td><td>Outline marker (title)</td><td><b>Ctrl+Alt+B</b></td><td>Outline marker (subtitle)</td></tr>
<tr><td><b>Ctrl+F2</b></td><td>Set / remove a bookmark</td><td><b>F2 / Shift+F2</b></td><td>Next / previous bookmark</td></tr>
</table>
<h3>2) Display and analysis</h3>
""" + _T + r"""
<tr><td><b>F9</b></td><td>Grafcets</td><td><b>Ctrl+Shift+O</b></td><td>Program outline</td></tr>
<tr><td><b>Ctrl+Shift+M</b></td><td>Mnemonics table</td><td><b>Ctrl+Shift+R</b></td><td>SA / R readings</td></tr>
<tr><td><b>F5</b></td><td>Refresh the check</td><td><b>F8</b></td><td>Problems panel</td></tr>
<tr><td><b>F7 / Shift+F7</b></td><td>Next / previous change</td><td><b>Ctrl+Shift+D</b></td><td>Compare with another file</td></tr>
<tr><td><b>Ctrl+Shift+W</b></td><td>Visible spaces</td><td><b>Ctrl+wheel</b></td><td>Text zoom</td></tr>
<tr><td><b>Ctrl+0</b></td><td>Default font size</td><td><b>Ctrl+F9</b></td><td>Compile</td></tr>
<tr><td><b>F1</b></td><td>This help</td><td><b>Alt+← / Alt+→</b></td><td>Previous / next help page</td></tr>
</table>
"""),
]


def groups(lang, compile_pages):
    """[(clé du groupe, [(ancre, titre, html), ...]), ...] pour la langue (fr ou en)."""
    en = lang != "fr"
    return [
        ("start", _START_EN if en else _START_FR),
        ("read", _READ_EN if en else _READ_FR),
        ("edit", _EDIT_EN if en else _EDIT_FR),
        ("analyse", _ANALYSE_EN if en else _ANALYSE_FR),
        ("print", _PRINT_EN if en else _PRINT_FR),
        ("compile", compile_pages),
        ("setup", _SETUP_EN if en else _SETUP_FR),
    ]
