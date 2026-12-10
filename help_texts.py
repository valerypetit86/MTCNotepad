"""
Aide à l'utilisation de MTC Notepad (Aide > menu « À propos »).

Chaque langue est une liste de sections (ancre, titre, corps HTML).
Langue absente : l'aide est affichée en anglais (le français reste la langue de référence).
Pour ajouter une langue : ajouter une entrée dans _TEXTS avec la même liste d'ancres.
"""

_FR = [
    ("grammar", "Le langage MTC en bref", r"""
<p>Ce chapitre résume l'écriture d'un programme MTC (langage PL/MTC). Le détail de chaque type de variable est donné dans
les pages suivantes.</p>
<h3>1) L'instruction</h3>
<p>Un programme MTC est une suite d'<b>instructions</b>. Une instruction = une <b>condition</b> suivie d'une ou plusieurs
<b>actions</b>.</p>
<ul>
<li>La condition commence en colonne 0.</li>
<li>Une <b>tabulation</b> sépare la condition de la première action.</li>
<li>Les actions suivantes sont sur des lignes qui commencent par une tabulation.</li>
<li>Une condition peut être coupée à la ligne, avant ou après un opérateur.</li>
<li>Le texte placé après l'action et une tabulation est un commentaire.</li>
</ul>
<p><b>Exemple :</b></p>
<pre>\L0 &amp; SQ5 &amp; (SMA1 # SMA2)  ⇥  KMA1  ⇥  commentaire
                            ⇥  HL3</pre>
<p><b>Lecture :</b> si L0 est à 0 <b>et</b> SQ5 est à 1 <b>et</b> (SMA1 <b>ou</b> SMA2) est à 1, alors KMA1 et HL3 sont mis
à 1.</p>
<h3>2) Les opérateurs</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Type</th><th>Opérateurs</th></tr>
<tr><td>Logiques</td><td><code>&amp;</code> ET, <code>#</code> OU, <code>\</code> NON</td></tr>
<tr><td>Comparaisons</td><td><code>= &lt;&gt; &lt; &gt; &lt;= &gt;= =&lt; =&gt;</code></td></tr>
<tr><td>Calculs</td><td><code>+ - * /</code></td></tr>
<tr><td>Groupes</td><td><code>( )</code> et <code>[ ]</code>. Les crochets s'appliquent à toute une expression, exemple
<code>[(A &amp; B) # C]</code>, et la rendent <b>passive</b> (voir <a href="#mtc-actif">Variables actives et
passives</a>)</td></tr>
</table>
<h3>3) Les actions</h3>
<p>Une action est <b>mémorisée</b> : la variable garde son état jusqu'à une autre action.</p>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Action</th><th>Effet</th></tr>
<tr><td><code>X</code></td><td>met X à 1</td></tr>
<tr><td><code>\X</code></td><td>remet X à 0</td></tr>
<tr><td><code>R100=R100+1</code></td><td>calcul sur un registre</td></tr>
<tr><td><code>1T5</code></td><td>active l'étape 5 de la séquence 1T</td></tr>
<tr><td><code>DT46=10</code></td><td>lance la temporisation 46 ; <code>LT46</code> passe à 1 à la fin</td></tr>
</table>
<p><b>Interdits :</b> une étape ne se remet pas à 0 (<code>\1T5</code>) ; une entrée ne se commande pas.</p>
<h3>4) Structure du fichier</h3>
<ul>
<li>Un <b>commentaire</b> est une ligne dont le premier caractère est <code>/</code>. Un <code>/</code> au milieu d'une
ligne est une division.</li>
<li>Le fichier contient trois lignes <code>//</code> : début, séparation déclarations / programme, fin.</li>
<li>Le compilateur convertit les noms en <b>majuscules</b>.</li>
<li>Les variables système (<code>L0</code> à <code>L25</code>, <code>E0</code> à <code>E26</code>,
<code>R0 R1 R10 R17-R20 R253</code>) sont connues du compilateur sans déclaration.</li>
</ul>
<h3>5) Écritures particulières</h3>
<ul>
<li><b>Entrée temporisée</b> : <code>SQ1(1.5)</code> = SQ1 à 1 sans interruption pendant 1,5 s. Une seule par condition — voir <a href="#mtc-temps">Temporisations</a>.</li>
<li><b>Routine utilisateur</b> : déclarée par <code>USER:DEMO(N,N;R,L)</code> (entrées ; sorties — N numérique,
S chaîne, R registre, L flag logique, E flag d'événement). Appel par <code>CALLI_DEMO(R100,5;R400,L50)</code> (exécution
immédiate) ou <code>CALLA_DEMO</code> (exécution en arrière-plan).</li>
<li><b>Fonction</b> : déclarée <code>USER:N=SIN(N;E)</code>, utilisée dans un calcul : <code>R101=SIN(R100;E100)</code>.</li>
</ul>
<p>Ces écritures dépendent de la série : voir <a href="#mtc8086-diff">MTC80 et MTC86 : différences</a>.</p>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>À retenir</b><br>
1) Une instruction = une condition, une <b>tabulation</b>, puis les actions.<br>
2) Une action est mémorisée : <code>X</code> met à 1, <code>\X</code> remet à 0.<br>
3) Une condition doit contenir au moins une <b>variable active</b>, sinon elle n'est jamais évaluée.</td></tr></table>
"""),
]

_EN = [
    ("grammar", "The MTC language in brief", r"""
<p>This chapter summarises how an MTC program (PL/MTC language) is written. Each variable type is detailed in the
following pages.</p>
<h3>1) The statement</h3>
<p>An MTC program is a list of <b>statements</b>. A statement = a <b>condition</b> followed by one or more
<b>actions</b>.</p>
<ul>
<li>The condition starts in column 0.</li>
<li>A <b>tab</b> separates the condition from the first action.</li>
<li>Further actions are on lines starting with a tab.</li>
<li>A condition can be split across lines, before or after an operator.</li>
<li>Text placed after the action and a tab is a comment.</li>
</ul>
<p><b>Example:</b></p>
<pre>\L0 &amp; SQ5 &amp; (SMA1 # SMA2)  ⇥  KMA1  ⇥  comment
                            ⇥  HL3</pre>
<p><b>Reading:</b> if L0 is 0 <b>and</b> SQ5 is 1 <b>and</b> (SMA1 <b>or</b> SMA2) is 1, then KMA1 and HL3 are set to
1.</p>
<h3>2) Operators</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Type</th><th>Operators</th></tr>
<tr><td>Logic</td><td><code>&amp;</code> AND, <code>#</code> OR, <code>\</code> NOT</td></tr>
<tr><td>Comparisons</td><td><code>= &lt;&gt; &lt; &gt; &lt;= &gt;= =&lt; =&gt;</code></td></tr>
<tr><td>Arithmetic</td><td><code>+ - * /</code></td></tr>
<tr><td>Groups</td><td><code>( )</code> and <code>[ ]</code>. Square brackets apply to a whole expression, example
<code>[(A &amp; B) # C]</code>, and make it <b>passive</b> (see <a href="#mtc-actif">Active and passive
variables</a>)</td></tr>
</table>
<h3>3) Actions</h3>
<p>An action is <b>latched</b>: the variable keeps its state until another action.</p>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Action</th><th>Effect</th></tr>
<tr><td><code>X</code></td><td>sets X to 1</td></tr>
<tr><td><code>\X</code></td><td>resets X to 0</td></tr>
<tr><td><code>R100=R100+1</code></td><td>calculation on a register</td></tr>
<tr><td><code>1T5</code></td><td>activates step 5 of sequence 1T</td></tr>
<tr><td><code>DT46=10</code></td><td>starts timer 46; <code>LT46</code> goes to 1 at the end</td></tr>
</table>
<p><b>Not allowed:</b> a step cannot be reset (<code>\1T5</code>); an input cannot be driven.</p>
<h3>4) File structure</h3>
<ul>
<li>A <b>comment</b> is a line whose first character is <code>/</code>. A <code>/</code> in the middle of a line is a
division.</li>
<li>The file holds three <code>//</code> lines: start, declarations / program separation, end.</li>
<li>The compiler converts names to <b>upper case</b>.</li>
<li>System variables (<code>L0</code> to <code>L25</code>, <code>E0</code> to <code>E26</code>,
<code>R0 R1 R10 R17-R20 R253</code>) are known to the compiler without declaration.</li>
</ul>
<h3>5) Special forms</h3>
<ul>
<li><b>Delayed input</b>: <code>SQ1(1.5)</code> = SQ1 at 1 without interruption for 1.5 s. Only one per condition — see <a href="#mtc-temps">Timers</a>.</li>
<li><b>User routine</b>: declared by <code>USER:DEMO(N,N;R,L)</code> (inputs; outputs — N numeric, S string, R register,
L logic flag, E event flag). Called by <code>CALLI_DEMO(R100,5;R400,L50)</code> (immediate execution) or
<code>CALLA_DEMO</code> (background execution).</li>
<li><b>Function</b>: declared <code>USER:N=SIN(N;E)</code>, used in a calculation: <code>R101=SIN(R100;E100)</code>.</li>
</ul>
<p>These forms depend on the series: see <a href="#mtc8086-diff">MTC80 and MTC86: differences</a>.</p>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Remember</b><br>
1) A statement = a condition, a <b>tab</b>, then the actions.<br>
2) An action is latched: <code>X</code> sets to 1, <code>\X</code> resets to 0.<br>
3) A condition must contain at least one <b>active variable</b>, otherwise it is never evaluated.</td></tr></table>
"""),
]

# --- Sections techniques MTC / MTC technical sections (insérées après « grammar ») ---
_TECH_FR = [
    ("mtc-principe", "MTC : principe de fonctionnement", r"""
<p>Ce chapitre décrit le <b>mode d'exécution</b> du MTC. C'est la clé pour comprendre pourquoi une machine exécute (ou
n'exécute pas) une action attendue.</p>

<h3>1) Un automate à fonctionnement événementiel</h3>
<p>Un automate classique est <b>cyclique</b> : il scrute ses entrées puis évalue tout son programme, en boucle.<br>
Le MTC n'est <b>pas</b> cyclique : il est <b>piloté par les interruptions</b> (<i>interrupt-driven</i> dans le manuel).
Il n'évalue une condition que lorsqu'une de ses variables <b>change d'état</b>.</p>
<ol>
<li>La carte d'entrées détecte le changement d'état d'un capteur.</li>
<li>Elle génère une <b>interruption</b> vers le processeur (CPU).</li>
<li>Le processeur identifie la variable qui a changé et son nouvel état.</li>
<li>Il évalue <b>uniquement</b> les conditions qui contiennent cette variable.</li>
<li>Pour chaque condition vraie, il exécute les actions de l'instruction.</li>
</ol>
<p><b>Exemple :</b> <code>SB1</code> passe à 1 → seules les conditions qui contiennent <code>SB1</code> sont évaluées.</p>

<h3>2) Conséquence : seul un changement d'état déclenche une évaluation</h3>
<p><b>Une condition n'est évaluée que sur le changement d'état d'une de ses variables actives.</b><br>
Une condition déjà vraie au repos ne déclenche donc <b>rien</b>.</p>
<p>C'est pour cela que :</p>
<ul>
<li>le programme démarre sur le flag système <code>L0</code>, mis à 1 à la mise sous tension
(voir <a href="#mtc-sys">Variables système</a>) ;</li>
<li>le passage d'une étape à la suivante se fait sur un <b>événement</b> : changement d'état d'une entrée, d'un flag,
fin de temporisation.</li>
</ul>

<h3>3) La file d'attente des variables internes (FIFO)</h3>
<p>Une <b>instruction</b> est une condition suivie de ses actions. Quand une instruction modifie une variable :</p>
<ul>
<li>une variable <b>externe</b> (sortie YV, KA, HL…) est commandée <b>immédiatement</b>, puis mémorisée par la carte de
sorties ;</li>
<li>une variable <b>interne</b> (étape, flag L, SA ou E) n'est <b>pas</b> modifiée immédiatement : son nouvel état est
rangé dans une <b>file FIFO</b> (<i>First In, First Out</i> : premier entré, premier sorti).</li>
</ul>
<p>Quand toutes les conditions de l'événement en cours ont été évaluées, la FIFO est <b>dépilée dans l'ordre
d'arrivée</b>. Chaque variable dépilée provoque à son tour l'évaluation des conditions qui la contiennent.</p>
<p><b>But :</b> pendant un même événement, toutes les instructions sont évaluées avec <b>le même état</b> des variables internes.</p>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Variable modifiée par une instruction</th><th>Prise en compte</th></tr>
<tr><td>Sortie logique (YV, KA, HL…)</td><td>immédiate</td></tr>
<tr><td>Étape de séquence (<code>1T5</code>)</td><td>différée, par la FIFO</td></tr>
<tr><td>Flag L ou SA (mise à 1 ou à 0)</td><td>différée, par la FIFO</td></tr>
<tr><td>Flag E : mise à 1</td><td>différée, par la FIFO</td></tr>
<tr><td>Flag E : remise à 0 (<code>\E100</code>)</td><td>immédiate et <b>passive</b> (aucune évaluation)</td></tr>
<tr><td>Flag associé <code>LT</code>, <code>LR</code>… remis à 0 par un chargement de valeur</td><td>immédiate et
<b>passive</b></td></tr>
</table>
<p><b>Passive</b> : la variable change d'état sans provoquer l'évaluation des conditions qui la contiennent.</p>

<h3>4) Exemple</h3>
<p>La séquence 1 est à l'étape 5. Sur l'arrivée du capteur <code>SQ5</code>, on veut <b>allumer le voyant HL1</b> et
<b>passer à l'étape 6</b>. Trois instructions sont écrites :</p>
<pre>1T5 &amp; SQ5     L100     instr. 1 : mémorise l'arrivée de SQ5 dans le flag L100
1T5 &amp; L100    1T6      instr. 2 : L100 à 1 → passage à l'étape 6
1T5 &amp; SQ5     HL1      instr. 3 : allumage du voyant</pre>
<p><b>Exécution par le MTC :</b></p>
<ol>
<li><code>SQ5</code> passe à 1. Les instructions qui contiennent SQ5 sont évaluées : 1 et 3.</li>
<li>Instruction 1 : la mise à 1 de <code>L100</code> est rangée dans la FIFO.</li>
<li>Instruction 3 : <code>HL1</code> est commandé <b>immédiatement</b> (variable externe).</li>
<li>Fin de l'événement SQ5. La FIFO est dépilée : <code>L100</code> passe à 1 et l'instruction 2 est évaluée.</li>
<li>Instruction 2 : la séquence est toujours à 1T5 et L100 = 1 → passage à <code>1T6</code>.</li>
</ol>
<p><b>Résultat :</b> HL1 est allumé et la séquence est à l'étape 6.</p>
<p><b>Sans FIFO</b>, la mise à 1 de L100 aurait fait passer la séquence à l'étape 6 avant l'évaluation de l'instruction 3.
La condition <code>1T5 &amp; SQ5</code> aurait alors été fausse, et <b>HL1 n'aurait jamais été allumé</b>.</p>

<h3>5) Mise sous tension</h3>
<ul>
<li>Toutes les séquences sont initialisées à l'<b>étape 0</b>, de façon <b>passive</b> : les conditions qui contiennent
l'étape 0 ne sont pas évaluées.</li>
<li>Le système met le flag <b>L0</b> à 1 : c'est là que se fait l'initialisation des registres et des sorties
(instruction <code>L0</code> … <code>\L0</code>).</li>
<li>Les flags <b>L</b> et <b>SA</b> sont <b>conservés</b> hors tension (mémoire sauvegardée) ; les flags <b>E</b> sont
remis à 0.</li>
</ul>

<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>À retenir</b><br>
1) Le MTC n'évalue une condition que sur le <b>changement d'état</b> d'une de ses variables.<br>
2) Les <b>sorties</b> sont commandées immédiatement ; les <b>étapes et les flags</b> passent par la FIFO.<br>
3) Pendant un même événement, toutes les instructions sont évaluées avec <b>le même état</b> des variables internes.</td></tr></table>
"""),

    ("mtc-actif", "MTC : variables actives et passives", r"""
<p>Ce chapitre complète <a href="#mtc-principe">Principe de fonctionnement</a> : il indique quelles variables
<b>déclenchent</b> l'évaluation d'une condition.</p>
<h3>1) Définitions</h3>
<ul>
<li>Variable <b>active</b> : son changement d'état provoque l'évaluation des conditions qui la contiennent, directement
(une entrée) ou par la FIFO (un flag L, une étape).</li>
<li>Variable <b>passive</b> : sa valeur est lue au moment où la condition est évaluée, mais son changement d'état ne
provoque <b>aucune</b> évaluation.</li>
</ul>
<p><b>Règle fondamentale : chaque condition doit contenir au moins une variable active.</b> Sinon, elle n'est
<b>jamais évaluée</b>, et ses actions ne sont jamais exécutées.</p>
<h3>2) Ce qui est passif dans une condition</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Élément passif</th><th>Exemple</th></tr>
<tr><td>Sortie logique</td><td><code>YV1</code>, <code>\YV2</code></td></tr>
<tr><td>Étape <b>niée</b></td><td><code>\2T0</code> (« la séquence 2 n'est pas à l'étape 0 »)</td></tr>
<tr><td>Flag E <b>nié</b></td><td><code>\E100</code></td></tr>
<tr><td>Comparaison numérique</td><td><code>(R100&gt;50)</code></td></tr>
<tr><td>Toute expression entre crochets</td><td><code>[SQ1 &amp; SQ2]</code></td></tr>
<tr><td>Flag associé remis à 0 par un chargement</td><td><code>LT1</code>, <code>LR100</code> (au moment du
chargement)</td></tr>
</table>
<h3>3) Exemples (manuel PL/MTC)</h3>
<pre>SM1 &amp; [SQ1 &amp; SQ2]      HL1    évaluée seulement quand SM1 change d'état
[SQ1 &amp; SQ2]              HL3    JAMAIS évaluée : aucune variable active
YV1 &amp; \E100 &amp; [SQ1]     HL4    JAMAIS évaluée : sortie, E nié, crochets, tout est passif</pre>
<p>La <a href="#check">vérification du code</a> signale ce dernier cas : <i>« Condition sans variable active : elle ne sera
jamais évaluée »</i>.</p>
<p><b>Utilité des crochets :</b> lire l'état de SQ1 et SQ2 sans que leurs changements d'état déclenchent l'instruction.
Seul SM1 la déclenche.</p>
<h3>4) Comparaisons et variables numériques des cartes NM</h3>
<p>Une comparaison est toujours passive. Pour une variable numérique matérielle (carte NM : <code>DC1</code>,
<code>DP1</code>…) :</p>
<ul>
<li>la variable placée <b>à gauche</b> de l'opérateur est <b>relue sur la carte</b> ;</li>
<li>la variable placée <b>à droite</b> utilise la dernière valeur lue (image mémoire).</li>
</ul>
<p><b>Exemple :</b> <code>SQ4 &amp; (R500&lt;DT5)</code> utilise la valeur image de DT5.</p>
<h3>5) Réagir à la remise à 0 d'une erreur : le flag L4</h3>
<p>La remise à 0 d'un flag E est passive : une condition <code>\E401</code> seule n'est donc jamais évaluée.</p>
<p>Pour traiter la disparition d'une erreur, le système fournit le flag <b>L4</b> :</p>
<ul>
<li>L4 est mis à 1 quand une erreur est posée ;</li>
<li>quand une erreur est remise à 0, L4 est remis à 0 puis remis à 1 <b>par la FIFO</b> (une fois par événement). Ce
changement d'état provoque l'évaluation des conditions qui contiennent L4.</li>
</ul>
<pre>\E100 &amp; L4       \HL1       éteint HL1 quand E100 retombe à 0</pre>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>À retenir</b><br>
1) Seul le changement d'état d'une variable <b>active</b> provoque l'évaluation d'une condition.<br>
2) Sorties, étapes niées, flags E niés, comparaisons et crochets sont <b>passifs</b>.<br>
3) Une condition sans variable active n'est <b>jamais</b> évaluée.</td></tr></table>
"""),

    ("mtc-seq", "MTC : séquences et étapes (grafcet)", r"""
<p>Le MTC réalise les grafcets avec des <b>séquences</b>. Chaque séquence est une variable à plusieurs états : ses
<b>étapes</b>.</p>
<h3>1) Séquences et étapes</h3>
<ul>
<li><b>100 séquences</b> (<code>0T</code> à <code>99T</code>) de <b>100 étapes</b> chacune (<code>0T0</code> à
<code>99T99</code>). On déclare la <b>séquence</b> (<code>1T</code>), pas chaque étape.</li>
<li>Une séquence n'est qu'à <b>une seule étape à la fois</b>. Activer une étape (<code>1T5</code>) désactive l'étape
précédente de la même séquence.</li>
<li>On peut revenir en arrière ou sauter à n'importe quelle étape (<code>1T0</code>, <code>1T12</code>).</li>
<li>Une étape <b>ne se remet pas à 0</b> : <code>\1T5</code> est une erreur. Pour quitter une étape, on en active une
autre.</li>
<li>L'activation d'une étape passe par la <b>FIFO</b> : les conditions qui contiennent la nouvelle étape sont évaluées
après la fin de l'événement en cours (voir <a href="#mtc-principe">Principe de fonctionnement</a>).</li>
<li>À la mise sous tension, toutes les séquences sont à l'étape 0, de façon passive.</li>
</ul>
<p><b>Exemple :</b></p>
<pre>1T2 &amp; SQ3      1T3      étape 2 + capteur SQ3 → passage à l'étape 3
1T3            YV1      à l'étape 3, électrovanne YV1 à 1</pre>
<h3>2) Parallélisme et synchronisation</h3>
<p>Le parallélisme s'obtient avec <b>plusieurs séquences</b>. Elles se synchronisent par leurs conditions.</p>
<p><b>Exemple :</b> <code>1T1 &amp; \2T0 → 1T2</code> : la séquence 1 passe à l'étape 2 si la séquence 2 n'est plus à
l'étape 0.</p>
<p><b>Attention :</b> <code>\2T0</code> est passif (étape niée). Il faut une autre variable active dans la condition, ici
l'étape <code>1T1</code>.</p>
<h3>3) Forçage</h3>
<p>Une étape peut être activée par une instruction qui ne cite aucune étape de sa séquence : c'est un <b>forçage</b>.</p>
<p><b>Exemple :</b> <code>L50 &amp; SB2 → 1T0</code> (remise à l'étape initiale par un bouton).</p>
<p>Sur le grafcet, le forçage est repéré par <code>↯</code> et une barre violette.</p>
<h3>4) Du code au grafcet</h3>
<p>Le MTC n'a pas de notion de « transition » : il n'y a que des instructions « condition → actions ». MTC Notepad les
interprète ainsi :</p>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Dans le code</th><th>Sur le grafcet</th></tr>
<tr><td>Instruction dont la condition cite <code>1T3</code> et dont une action est <code>1T4</code></td><td><b>Transition</b>
de l'étape 3 vers l'étape 4. La <b>réceptivité</b> est le reste de la condition</td></tr>
<tr><td>Autres actions de cette instruction (<code>YV1</code>, <code>R100=0</code>…)</td><td>Actions de l'étape (rectangle
à droite), avec leur condition si elle va au-delà de l'étape</td></tr>
<tr><td>Plusieurs instructions qui partent d'une même étape</td><td><b>Divergence en OU</b></td></tr>
<tr><td>Instruction qui active plusieurs étapes, ou condition qui cite plusieurs étapes en ET</td><td>Double trait
(divergence / convergence en ET), tel qu'écrit dans le code</td></tr>
<tr><td>Activation d'une étape située plus haut</td><td>Trait bleu de retour</td></tr>
</table>
<p><b>Attention :</b> une séquence n'ayant qu'une étape active, une condition qui exige deux étapes <b>de la même
séquence</b> n'est jamais vraie. La vérification du code le signale. Le vrai parallélisme passe par plusieurs
séquences.</p>
<h3>5) Couleurs d'anomalie</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Couleur</th><th>Signification</th></tr>
<tr><td>Orange</td><td>étape inatteignable depuis l'étape 0</td></tr>
<tr><td>Rouge</td><td>étape sans transition de sortie (séquence bloquée)</td></tr>
<tr><td>Jaune</td><td>étape citée dans une condition mais jamais activée</td></tr>
</table>
<p>Ces cas sont presque toujours des restes de modification ou des erreurs de numérotation.</p>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>À retenir</b><br>
1) Une séquence n'est qu'à <b>une étape à la fois</b> ; on la fait évoluer en activant une autre étape.<br>
2) Une étape ne se remet jamais à 0 ; son activation passe par la FIFO.<br>
3) Le parallélisme se fait avec <b>plusieurs séquences</b>, synchronisées par leurs conditions.</td></tr></table>
"""),

    ("mtc-temps", "MTC : temporisations, compteurs et registres", r"""
<p>Ce chapitre décrit les variables <b>numériques</b> du MTC : registres, temporisations, entrées temporisées.</p>
<h3>1) Registres (R0 à R999)</h3>
<ul>
<li>1000 registres. Plage : <b>−999999,999 à +999999,999</b>.</li>
<li>La valeur est stockée sous forme entière : elle est <b>arrondie au nombre de décimales déclaré</b> (3 par défaut).
<br><b>Exemple :</b> <code>R100[.1]</code> puis <code>R100=2.5/2</code> → R100 vaut 1,2.</li>
<li>Un calcul qui déborde donne <b>−2147483,648</b> et met à 1 le flag d'erreur <b>E004</b>.</li>
<li><b>Flag associé LR</b> (déclaration <code>R450/LR450</code>) : <b>LR = 1 quand le registre est ≤ 0</b>, 0 quand il est
&gt; 0. La remise à 0 de LR est immédiate ; sa mise à 1 passe par la FIFO.</li>
</ul>
<p><b>Utilité de LR :</b> réaliser un <b>compteur dégressif</b>. Le registre est chargé avec le nombre de pièces, décrémenté
à chaque pièce ; LR passe à 1 à zéro et déclenche la suite (voir <a href="#mtc-recettes">Recettes classiques</a>).</p>
<h3>2) Temporisations logicielles (DT0 à DT255)</h3>
<ul>
<li>256 temporisations <b>dégressives</b>, déclarées par paire <code>DT1/LT1</code>.</li>
<li><code>DT1</code> contient le temps restant ; <code>LT1</code> passe à 1 quand il atteint 0.</li>
<li>Valeur en <b>secondes</b> : <code>DT1=5.2</code> = 5,2 s. Décompte par pas de <b>10 ms</b>. Maximum 999999,999.</li>
</ul>
<p><b>Exemple :</b></p>
<pre>1T3 &amp; SQ4      DT1=2.5     arrivée en position : lancement d'une tempo de 2,5 s
1T3 &amp; LT1      1T4         fin de tempo : passage à l'étape 4</pre>
<ul>
<li>Le chargement de <code>DT1</code> remet <code>LT1</code> à 0 <b>de façon passive</b> (aucune évaluation). Chargement et
test peuvent donc être écrits <b>dans la même étape</b>, comme ci-dessus. Le compilateur ajoute de façon invisible
<code>(\LT1)</code> devant le chargement.</li>
<li><code>DT1</code> peut être lu dans une comparaison (passive) pour connaître le temps restant.</li>
<li>Mesure d'un temps écoulé : <code>DT1=1000</code> au départ, puis <code>R200=1000-DT1</code> à l'arrivée.</li>
</ul>
<h3>3) Entrée temporisée : <code>SQ1(1.5)</code></h3>
<p>La condition est évaluée <b>1,5 s après</b> le passage de l'entrée à l'état demandé, <b>seulement si elle a toujours cet
état</b> à ce moment.</p>
<ul>
<li>Temporisation <b>non mémorisée</b> : une impulsion plus courte est ignorée.</li>
<li>Délai en secondes : constante, registre ou expression. <b>Exemple :</b> <code>SQ1(2.5*R150)</code>.</li>
<li>Les <b>autres variables</b> de la condition ne sont lues qu'à la fin du délai ; leur état entre-temps est
ignoré.</li>
<li><b>Une seule entrée temporisée par condition.</b> Chacune utilise en interne deux flags L attribués par le
compilateur (aucune déclaration à faire).</li>
</ul>
<h3>4) Temporisations matérielles des entrées</h3>
<p>Réalisées par la carte d'entrées, sans charge pour le processeur, par <b>restricteur</b> de la déclaration :</p>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Restricteur</th><th>Effet</th></tr>
<tr><td><code>SQ3[DY1=100]</code></td><td>retard à l'activation (ms)</td></tr>
<tr><td><code>[DY2=…]</code></td><td>retard à la retombée (ms)</td></tr>
<tr><td><code>[DY3=…]</code></td><td>retard aux deux changements (ms)</td></tr>
<tr><td><code>[DB=…]</code></td><td>antirebond (ms)</td></tr>
</table>
<p><b>Attention aux unités :</b> secondes pour <code>DT</code> et les entrées temporisées, <b>millisecondes</b> pour
<code>DY</code> et <code>DB</code>.</p>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>À retenir</b><br>
1) Une valeur de registre est arrondie au nombre de décimales déclaré.<br>
2) <code>DT</code> décompte le temps restant ; <code>LT</code> passe à 1 à la fin. Le chargement remet LT à 0 sans
évaluation.<br>
3) Une entrée temporisée exige l'état <b>à la fin</b> du délai ; une seule par condition.</td></tr></table>
"""),

    ("mtc-decl", "MTC : déclarations, adresses et restricteurs", r"""
<p>La partie déclarations associe chaque <b>nom</b> de variable à une <b>adresse</b> matérielle ou à une zone mémoire.</p>
<p>Format : <code>Nom[restricteurs] ⇥ Adresse ⇥ Commentaire</code> (⇥ = tabulation). Le compilateur convertit les noms en
<b>majuscules</b>.</p>
<h3>1) Adresses</h3>
<p>Une adresse s'écrit <code>carte/type/index</code>.</p>
<p><b>Exemples :</b></p>
<ul>
<li><code>32/BI/06</code> = carte <b>32</b>, type <b>BI</b> (entrée logique), index <b>06</b> ;</li>
<li><code>136/BO/30</code> = sortie logique (BO) ;</li>
<li><code>0/PIO/00</code> = carte PIO (MTC88).</li>
</ul>
<p>Plages d'adresses selon le modèle :</p>
<ul>
<li>MTC86 : cartes BI numérotées 32 à 40 (index 0 à 31) ;</li>
<li>MTC88 : PIO de 0 à 31 (index 0 à 15) ;</li>
<li>MTC90 : entrées carte 1, sorties carte 0 (index 0 à 23) ; extension SIO : entrées carte 7 (0 à 23), sorties carte 6
(0 à 23) — voir <a href="#mtc90-wiring">Raccordements MTC90</a>.</li>
</ul>
<p>Deux variables à la <b>même adresse</b> sont une erreur (sauf adresses NM).</p>
<h3>2) Noms multiples et déclarations sans adresse</h3>
<ul>
<li>Un nom peut en contenir deux : <code>DT1/LT1</code> (valeur + flag associé), <code>R450/LR450</code>, ou un nom
littéral <code>L200/HOME</code> (le flag L200 s'appelle aussi HOME).</li>
<li><b>Commutateur à positions</b> : <code>SA1:0</code>, <code>SA1:1</code>, <code>SA1:3</code>… (ou <code>SM8:1</code>)
sont des <b>variables distinctes</b>, une par position, chacune avec son adresse. <code>SA1</code> et <code>SA1:0</code>
sont deux variables différentes.</li>
<li>Déclaration <b>sans adresse</b> : <code>SOMME ⇥ REGISTER</code> ou <code>TEMP ⇥ LOGICAL</code>. Le compilateur
attribue un registre ou un flag libre.</li>
</ul>
<h3>3) Restricteurs</h3>
<p>Un restricteur, écrit entre crochets après le nom, précise le comportement de la variable.</p>
<p><b>Exemple :</b> <code>R120[.1 &lt;500 &gt;0 S]</code> = registre affiché avec 1 décimale, saisie limitée de 0 à 500,
réglage produit.</p>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Variable</th><th>Restricteur</th><th>Effet</th></tr>
<tr><td rowspan="6">Registre</td><td><code>.n</code></td><td>nombre de décimales (0 à 3)</td></tr>
<tr><td><code>&lt;v</code> / <code>&gt;v</code></td><td>valeur maximale / minimale acceptée à la saisie</td></tr>
<tr><td><code>S</code></td><td>registre de <b>réglage produit</b> (sauvegardé / rechargé avec le produit)</td></tr>
<tr><td><code>MS</code></td><td>registre de <b>réglage machine</b> (indépendant du produit)</td></tr>
<tr><td><code>R</code> / <code>RT</code></td><td>« reportable » / déclencheur de rapport vers le superviseur</td></tr>
<tr><td><code>P</code></td><td>protégé en saisie clavier</td></tr>
<tr><td>Flag SA</td><td><code>S</code>, <code>P</code></td><td>réglage (transmis au superviseur à la saisie) ; protégé en
saisie</td></tr>
<tr><td>Flag E</td><td><code>[1]</code> <code>[2]</code> <code>[3]</code></td><td>priorité : 1 = machine <b>arrêtée</b> par
un défaut ; 2 = cycle automatique arrêté par une cause extérieure (<b>attente</b>) ; 3 = <b>avertissement</b></td></tr>
<tr><td rowspan="5">Entrée</td><td><code>DB=ms</code></td><td>antirebond (0 à 32767 ms)</td></tr>
<tr><td><code>DY1</code>, <code>DY2</code>, <code>DY3</code></td><td>retard à l'activation, à la retombée, aux deux
(ms)</td></tr>
<tr><td><code>N</code>, <code>TTL</code></td><td>entrée Namur ou TTL (au lieu d'un contact sec)</td></tr>
<tr><td><code>DI</code></td><td>active le diagnostic matériel</td></tr>
<tr><td><code>SDP=n</code></td><td>l'entrée est un bouton du panneau logiciel (SDP), n = 0 à 9</td></tr>
</table>
<p>Les restricteurs <code>S</code>, <code>MS</code>, <code>R</code> et <code>RT</code> d'un registre sont <b>mutuellement
exclusifs</b>. La vérification du code contrôle chaque restricteur selon le type de la variable.</p>
<h3>4) Variables à flag associé</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Variable numérique</th><th>Flag associé</th></tr>
<tr><td><code>DT</code> (temporisation)</td><td><code>LT</code> : à 1 quand la valeur est nulle</td></tr>
<tr><td><code>R</code> (registre)</td><td><code>LR</code> : à 1 quand la valeur est ≤ 0</td></tr>
<tr><td><code>DP</code>, <code>DV</code>, <code>DB</code>, <code>DQ</code>, <code>AL</code> (variables NM)</td><td><code>LP</code>,
<code>LV</code>, <code>LB</code>, <code>LQ</code>, <code>LL</code></td></tr>
</table>
<p>Le numéro du flag doit être celui de la variable : <code>DT14/LT15</code> est une erreur (« Flag associé
incorrect »).</p>
<h3>5) Dénominations usuelles</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Entrées</th><th>Sorties</th></tr>
<tr><td><b>SQ</b> détecteur de position, <b>SM</b> sélecteur manuel, <b>SB</b> bouton-poussoir, <b>SP</b> pressostat,
<b>SL</b> détecteur de niveau</td><td><b>YV</b> électrovanne, <b>KA</b> relais, <b>KM</b> contacteur, <b>HL</b>
voyant</td></tr>
</table>
<p>Ces préfixes sont des conventions de repérage : pour l'automate, seule l'adresse compte.</p>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>À retenir</b><br>
1) Déclaration = nom, tabulation, adresse <code>carte/type/index</code>, tabulation, commentaire.<br>
2) Deux variables à la même adresse sont une erreur ; <code>SA1</code> et <code>SA1:0</code> sont deux variables.<br>
3) Le flag associé porte le même numéro que sa variable (<code>DT1/LT1</code>).</td></tr></table>
"""),

    ("mtc-sys", "MTC : variables système", r"""
<p>Les variables système sont réservées à l'exécutif du MTC (version 5.2 d'après le manuel). Le compilateur les connaît
sans déclaration : <code>L0</code> à <code>L25</code>, <code>E0</code> à <code>E26</code>,
<code>R0 R1 R10 R17 R18 R19 R20 R253</code>.</p>
<h3>1) Flags logiques système</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Flag</th><th>Rôle</th></tr>
<tr><td><b>L0</b></td><td>Flag d'<b>initialisation</b> : mis à 1 par le système à la mise sous tension. Sert à initialiser
registres et sorties, puis est remis à 0 (<code>\L0</code>).</td></tr>
<tr><td><b>L1</b> / <b>L2</b></td><td>Modification au clavier d'un registre R1 à R999 (L1), ou de R0 (L2).<br>
<b>Exemple :</b> <code>L1 &amp; (R100&gt;100)</code> = valeur supérieure à 100 saisie dans R100.</td></tr>
<tr><td><b>L4</b></td><td>Au moins un flag E est à 1. Sert aussi à traiter la remise à 0 d'une erreur
(<code>\E100 &amp; L4</code>) — voir <a href="#mtc-actif">Variables actives et passives</a>.</td></tr>
<tr><td><b>L5</b></td><td>Clignotant 1 Hz (1 s à 1, 1 s à 0).</td></tr>
<tr><td><b>L7</b> / <b>L12</b></td><td>Inhibe l'<b>envoi</b> (L7) ou l'<b>affichage</b> (L12) des messages d'erreur E.</td></tr>
<tr><td><b>L8</b></td><td>Une touche du clavier a été appuyée (reste à 1).</td></tr>
<tr><td><b>L9</b></td><td>Une valeur négative a été chargée dans un registre qui a un flag LR.</td></tr>
<tr><td><b>L11</b></td><td>Un message vient d'être transmis (utilisé avec la routine MWQ).</td></tr>
<tr><td><b>L13</b> à <b>L15</b></td><td>Autorisent le balayage des claviers et modules matriciels.</td></tr>
<tr><td><b>L16</b></td><td><b>Verrouillage de la saisie</b> : plus de saisie clavier dans les registres et les flags SA
(une tentative met E23 à 1). La modification par liaison série reste possible.</td></tr>
<tr><td><b>L17</b></td><td>Flag <b>immédiat</b> : mis à 1 sans passer par la FIFO, remis à 0 à la fin de chaque
événement. Permet la marche / arrêt par un seul bouton (voir <a href="#mtc-recettes">Recettes</a>).</td></tr>
<tr><td><b>L19</b></td><td>Active la <b>trace FIFO</b> : l'historique des mises à 1 / à 0 des variables internes est
enregistré et consultable dans le menu Diagnostic du MTC. À activer au départ du cycle automatique pour analyser un
défaut.</td></tr>
</table>
<h3>2) Registres et flags d'erreur système</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Variable</th><th>Rôle</th></tr>
<tr><td><b>R1</b></td><td>Temps d'attente du processeur (indicateur de charge de la CPU).</td></tr>
<tr><td><b>R10</b></td><td>Mode et vitesse de la liaison série (<code>R10 = m bbbbb</code>).</td></tr>
<tr><td><b>R18</b> / <b>R19</b></td><td>Date (aammjj) / heure (hhmmss).</td></tr>
<tr><td><b>R20</b> / <b>R253</b></td><td>Nom de nœud (4 caractères codés) / numéro de machine, pour le réseau SKFNET.</td></tr>
<tr><td><b>E4</b></td><td>Dépassement de capacité dans un calcul.</td></tr>
</table>
<p><b>Attention :</b> ces numéros sont ceux du manuel de l'exécutif 5.2. Les vérifier sur l'exécutif de la machine avant de
s'y fier dans un cas critique.</p>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>À retenir</b><br>
1) <b>L0</b> = initialisation à la mise sous tension, à remettre à 0 après usage.<br>
2) <b>L4</b> permet de traiter la disparition d'une erreur ; <b>L5</b> est un clignotant 1 Hz.<br>
3) <b>L19</b> active la trace FIFO, outil de diagnostic du menu Diagnostic.</td></tr></table>
"""),

    ("mtc-recettes", "MTC : recettes classiques", r"""
<p>Schémas d'écriture courants dans les programmes d'exploitation, avec leur justification.<br>
Colonnes : condition ⇥ action ⇥ commentaire.</p>
<h3>1) Initialisation à la mise sous tension</h3>
<pre>L0         R253=87654       numéro de machine
           R100=1000        valeurs initiales
           \L0              L0 ne sert qu'une fois</pre>
<p><b>But :</b> donner un état connu aux registres et aux sorties au démarrage.</p>
<h3>2) Temporisation dans une étape</h3>
<pre>1T1        DT1=2            chargement de 2 s (LT1 remis à 0)
1T1 &amp; LT1  1T2              2 s plus tard : étape suivante</pre>
<p>Le test de <code>LT1</code> est dans la même étape que le chargement. C'est possible car la remise à 0 de LT1 par le
chargement est <b>passive</b>.</p>
<h3>3) Compteur dégressif</h3>
<pre>1T2        R450=R450-1      décrément à chaque passage
1T2 &amp; LR450  HL1             LR450 = 1 quand R450 ≤ 0</pre>
<p><b>But :</b> déclencher une action après un nombre de pièces chargé dans R450.</p>
<h3>4) Marche / arrêt par un seul bouton (flag immédiat L17)</h3>
<pre>SH1 &amp; \HL1          HL1
                    L17
SH1 &amp; HL1 &amp; \L17    \HL1</pre>
<p><b>Problème :</b> une sortie est commandée immédiatement. Au même appui sur SH1, la deuxième instruction lirait HL1
déjà à 1 et l'éteindrait aussitôt.</p>
<p><b>Solution :</b> L17 est mis à 1 immédiatement par la première instruction et remis à 0 en fin d'événement. Pendant cet
événement, <code>\L17</code> est faux et bloque la deuxième instruction.</p>
<p><b>Résultat :</b> un appui sur deux allume HL1, un appui sur deux l'éteint.</p>
<h3>5) Clignotement</h3>
<pre>L5         HL1
\L5        \HL1</pre>
<p>L5 est le clignotant système 1 Hz.</p>
<h3>6) Gestion d'un défaut</h3>
<pre>SP25         E104           défaut « pression basse »
\SP25        \E104
E104         \YV10          coupure de l'actionneur concerné
\E104 &amp; L4   1T0            traitement de la disparition du défaut (par L4)</pre>
<p><code>\E104</code> seul est passif : L4 fournit l'événement qui provoque l'évaluation.</p>
<h3>7) Surveillance par entrée temporisée</h3>
<pre>SQ12(3)    E105             SQ12 à 1 pendant 3 s sans interruption : défaut</pre>
<p>Si SQ12 retombe avant 3 s, rien ne se passe (temporisation non mémorisée).</p>
<h3>8) Calcul et appel de routine</h3>
<pre>1T4        R485=R163*20.45/1000
           CALLI_CVDA       routine fournie par le système (conversion)</pre>
<ul>
<li>Appel en ligne : <code>CALLI_NOM(entrées ; sorties)</code>.</li>
<li>Appel en arrière-plan : <code>CALLA_NOM</code>.</li>
<li>Fonction dans un calcul : <code>R101=SIN(R100;E100)</code>.</li>
<li>Le caractère entre <code>CALLI</code> et le nom peut être n'importe lequel sauf l'espace ; <code>_</code> par
usage.</li>
</ul>
<p>Le MTC80 n'accepte ni multiplication / division ni appel de routine : voir
<a href="#mtc8086-diff">MTC80 et MTC86 : différences</a>.</p>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>À retenir</b><br>
1) Initialiser sur <b>L0</b>, puis remettre L0 à 0.<br>
2) Chargement et test d'une temporisation peuvent être dans la même étape.<br>
3) Une sortie est commandée immédiatement : penser à L17 quand une même instruction lit et écrit la sortie.</td></tr></table>
"""),

    ("mtc-debug", "MTC : pourquoi ma condition ne se déclenche pas ?", r"""
<p>Liste de contrôle quand une action attendue ne s'exécute pas, classée par ordre de probabilité. La plupart des cas
s'expliquent par le fonctionnement <b>événementiel</b> du MTC (voir <a href="#mtc-principe">Principe de
fonctionnement</a>).</p>
<h3>1) Les causes liées à l'évaluation</h3>
<ol>
<li><b>Aucune variable active</b> : la condition ne contient que des sorties, des flags E niés, des étapes niées, des
comparaisons ou des crochets. Elle n'est jamais évaluée. La <a href="#check">vérification du code</a> le signale.</li>
<li><b>Aucun changement d'état</b> : une condition n'est évaluée que sur le changement d'état d'une de ses variables
actives. Si tout est déjà vrai, il manque un événement : passer par un flag, une entrée ou une étape.</li>
<li><b>Étape déjà quittée</b> : la condition cite <code>1T5</code> mais la séquence est déjà à l'étape suivante.
L'activation d'une étape passe par la FIFO : pendant l'événement en cours, les instructions sont évaluées avec
l'<b>ancienne</b> étape.</li>
<li><b>Flag E remis à 0</b> : la remise à 0 est passive. Une condition qui attend <code>\E100</code> seule n'est jamais
évaluée. Écrire <code>\E100 &amp; L4</code>.</li>
<li><b>Ordre des instructions</b> : pour les variables <b>externes</b> (sorties), commandées immédiatement, l'ordre
d'écriture compte. Pour les variables <b>internes</b> (flags, étapes), c'est l'ordre de la FIFO.</li>
</ol>
<h3>2) Les causes liées aux temporisations et aux valeurs</h3>
<ol start="6">
<li><b>Entrée temporisée retombée</b> : <code>SQ1(1.5)</code> exige l'état <b>à la fin</b> des 1,5 s. Un rebond ou une
impulsion courte annule l'évaluation.</li>
<li><b>Deux entrées temporisées</b> dans une même condition : interdit, une seule.</li>
<li><b>Valeur arrondie</b> : un registre à 0 décimale transforme <code>R100=2.5/2</code> en 1. Une comparaison
<code>(R100=1.25)</code> n'est alors jamais vraie. Vérifier le restricteur <code>[.n]</code>.</li>
</ol>
<h3>3) Les causes liées à l'état mémorisé</h3>
<ol start="9">
<li><b>Flags conservés hors tension</b> : les flags L et SA gardent leur état (mémoire sauvegardée), les flags E sont
remis à 0. Un état « bloqué » après redémarrage vient souvent d'un flag L ou SA resté à 1.</li>
<li><b>Étape jamais activée ou inatteignable</b> : voir les couleurs du grafcet (F9). Jaune = étape citée mais jamais
activée ; orange = étape inatteignable depuis l'étape 0.</li>
</ol>
<h3>4) Méthode dans MTC Notepad</h3>
<ol>
<li>Sélectionner la variable de l'action attendue.</li>
<li>Clic droit &gt; <b>Références</b> : où elle est <b>écrite</b> (rouge) et où elle est <b>lue</b>.</li>
<li>Pour chaque instruction qui l'écrit, identifier la variable active qui la déclenche.</li>
<li>Sur la machine, activer la trace FIFO (<b>L19</b>) et consulter le menu Diagnostic du MTC.</li>
</ol>
<p>Une variable lue partout mais jamais écrite, ou l'inverse, est le premier suspect.</p>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>À retenir</b><br>
1) Pas d'évaluation sans <b>changement d'état</b> d'une variable active.<br>
2) Pendant un événement, étapes et flags gardent leur <b>ancien</b> état (FIFO).<br>
3) Les flags L et SA sont conservés hors tension, les flags E sont effacés.</td></tr></table>
"""),

    ("mtc-diag", "Messages de la vérification : ce qu'ils signifient", r"""
<p>Chaque message de la <a href="#check">vérification du code</a>, avec sa signification et la correction
habituelle.</p>
<h3>1) Messages généraux</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Message</th><th>Signification</th><th>Correction</th></tr>
<tr><td>Condition sans variable active</td><td>Aucune variable de la condition ne peut provoquer son évaluation (sortie,
E nié, étape niée, comparaison, crochets).</td><td>Ajouter une variable active (entrée, flag, étape).</td></tr>
<tr><td>Étape utilisée en condition mais jamais activée</td><td>Aucune instruction n'exécute <code>kTn</code>. L'instruction
qui la cite n'est jamais exécutée.</td><td>Ajouter la transition manquante, ou supprimer l'instruction inutile.</td></tr>
<tr><td>Une étape ne peut pas être remise à zéro</td><td><code>\1T5</code> n'existe pas : une séquence est toujours à une
étape.</td><td>Activer une autre étape.</td></tr>
<tr><td>Une entrée ne peut pas être commandée</td><td>Une action (<code>SQ1</code>) vise une entrée physique.</td>
<td>Vérifier l'adresse : entrée BI ou sortie BO ?</td></tr>
<tr><td>Variable non déclarée</td><td>Le nom ne figure dans aucune déclaration : faute de frappe, ou texte de commentaire
lu comme une variable.</td><td>Corriger le nom ; pour un commentaire, vérifier la tabulation.</td></tr>
<tr><td>Texte après l'expression (commentaire collé sans tabulation ?)</td><td><code>R240=R174+400 POUR MEULE</code> : le texte
suit l'expression après un simple espace.</td><td>Mettre une <b>tabulation</b> avant le commentaire.</td></tr>
<tr><td>Opérateur manquant avant « X »</td><td>Deux opérandes se suivent (<code>R1=R2 R3</code>).</td><td>Ajouter
<code>+ - * /</code> ou corriger.</td></tr>
<tr><td>Condition sans action (opérateur oublié en fin de ligne ?)</td><td>La condition se termine sans action : un
<code>&amp;</code> ou <code>#</code> manque peut-être en fin de ligne.</td><td>Compléter la condition ou ajouter
l'action.</td></tr>
<tr><td>Flag associé incorrect</td><td><code>DT14/LT15</code> : le flag doit porter le même numéro (<code>LT14</code>).</td>
<td>Corriger la déclaration.</td></tr>
<tr><td>Adresse déjà utilisée par …</td><td>Deux noms pour une même entrée ou sortie.</td><td>Garder un seul nom, sauf cas
voulu (adresses NM).</td></tr>
<tr><td>Routine non déclarée / inconnue</td><td>Appel de <code>CALLI_NOM</code> sans <code>USER:NOM(...)</code>. Une routine
fournie par le système peut ne pas être déclarée dans le fichier.</td><td>Déclarer la routine, ou ajouter son nom aux
« mots à ne jamais signaler ».</td></tr>
<tr><td>Arguments incorrects pour …</td><td>Le nombre d'entrées ou de sorties diffère de la déclaration
<code>USER:</code>.</td><td>Aligner l'appel sur la déclaration.</td></tr>
<tr><td>Indice hors plage</td><td>R, L, E : 0 à 999 ; SA : 0 à 99 ; DT : 0 à 255.</td><td>Corriger le numéro.</td></tr>
<tr><td>Variable déclarée mais jamais utilisée</td><td>Information : variable de réserve, ou reste d'une modification.</td>
<td>Conserver (réserve) ou supprimer. La description LIBRE / RESERVE masque l'information.</td></tr>
<tr><td>R255 : format attendu JJMMAA ou JJMMAA.NNN</td><td>La révision (R255) ne suit pas la convention date (+ numéro).</td>
<td><b>Exemple :</b> <code>211026</code> ou <code>211026.001</code>. Certains programmes anciens n'ont que la date.</td></tr>
</table>
<h3>2) Messages propres à la série</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Message</th><th>Signification</th><th>Correction</th></tr>
<tr><td>MTC80 : une étape niée … / « \ » devant une parenthèse …</td><td>Le compilateur MTC80 n'accepte pas la négation d'une
étape ni d'une parenthèse.</td><td>Réécrire avec des flags intermédiaires.</td></tr>
<tr><td>MTC80 : une comparaison … / nombre décimal … / n'accepte que + et -</td><td>Le MTC80 calcule en entiers (± 999999),
sans multiplication, division ni comparaison dans une condition.</td><td>Voir
<a href="#mtc8086-diff">MTC80 et MTC86 : différences</a>.</td></tr>
<tr><td>MTC80 : appel à écrire CALLI(NOM)</td><td>Sur MTC80, les paramètres d'une routine passent par des registres
convenus.</td><td>Écrire <code>CALLI(NOM)</code>.</td></tr>
<tr><td>… au-delà du maximum d'un MTCxx</td><td>Avertissement : une capacité de l'automate est dépassée (déclarations,
séquences, étapes, flags, cartes…).</td><td>Vérifier l'implantation ; regrouper ou supprimer des variables.</td></tr>
<tr><td>Étape … : 100 étapes au plus par séquence</td><td>Numéro d'étape supérieur à 99.</td><td>Renuméroter.</td></tr>
<tr><td>MTC90 : carte inconnue / index au-delà de …</td><td>Adresse d'entrée / sortie inexistante sur un MTC90 (entrées
cartes 1 et 7, sorties cartes 0 et 6).</td><td>Voir <a href="#mtc90-wiring">Raccordements MTC90</a>.</td></tr>
</table>
"""),

    ("mtc-style", "Écrire un programme MTC maintenable", r"""
<p>Règles tirées de l'analyse de programmes en production, anciens compris, et de ce qui fait gagner du temps au
dépannage.</p>
<h3>1) Présentation</h3>
<ol>
<li><b>Une tabulation avant chaque commentaire.</b> Un texte collé à l'action par un simple espace est, au mieux, ignoré
par le compilateur ; au pire, lu comme une variable. Deux tabulations après une condition annoncent un commentaire
(« condition ⇥⇥ texte »).</li>
<li><b>Les lignes de commentaire commencent par <code>/</code>.</b> Pour désactiver du code, le mettre en commentaire
<b>avec une phrase d'explication</b>. Sinon, le prochain intervenant ne saura pas s'il est abandonné ou oublié.</li>
<li><b>Titres de sections</b> : <code>/ ***** EVENTS *****</code> dans le programme. Le plan du programme les reprend pour
naviguer.</li>
</ol>
<h3>2) Traçabilité</h3>
<ol start="4">
<li><b>Tenir l'historique à jour</b> : date, initiales, nature de la modification.</li>
<li><b>Mettre à jour R255</b> à chaque version (<code>JJMMAA</code> ou <code>JJMMAA.NNN</code>). C'est ce qui permet de
savoir quel programme est chargé dans quelle machine.</li>
<li><b>Avant d'intervenir</b> : relever les registres de réglage et les flags SA (<b>Relevé SA / R</b>, Ctrl+Maj+R), puis
comparer après l'intervention.</li>
</ol>
<h3>3) Déclarations</h3>
<ol start="7">
<li><b>Tout déclarer</b>, avec un commentaire utile : « position basse bras de taillage », pas « SQ12 ».</li>
<li><b>Classer les déclarations par adresse.</b> La table des mnémoniques permet de contrôler cet ordre et montre les
adresses libres.</li>
<li><b>Une variable, un rôle.</b> Ne pas réutiliser un flag L « temporaire » pour deux fonctions. Un flag écrit à deux
endroits sans lien est la cause de défaut la plus fréquente : le vérifier avec les références croisées.</li>
</ol>
<h3>4) Séquences et conditions</h3>
<ol start="10">
<li><b>Démarrer chaque séquence à l'étape 0</b>, avec une condition de départ explicite. Numéroter les étapes dans l'ordre
du cycle, en laissant des numéros libres pour les ajouts.</li>
<li><b>Une condition = une idée.</b> Découper les conditions très longues en flags intermédiaires nommés. Couper les
lignes avant ou après un opérateur.</li>
<li><b>Attention aux unités</b> : secondes pour <code>DT</code> et les entrées temporisées, millisecondes pour
<code>DB</code> et <code>DY</code>.</li>
</ol>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>À retenir</b><br>
1) Tabulation avant chaque commentaire ; code désactivé = commentaire <b>expliqué</b>.<br>
2) Historique et R255 à jour à chaque modification.<br>
3) Une variable, un rôle ; vérifier avec les références croisées.</td></tr></table>
"""),
]


_TECH_EN = [
    ("mtc-principe", "MTC: how it works", r"""
<p>This chapter describes the MTC <b>execution mode</b>. It is the key to understanding why a machine performs (or does
not perform) an expected action.</p>

<h3>1) An event-driven controller</h3>
<p>A classic PLC is <b>cyclic</b>: it scans its inputs then evaluates its whole program, in a loop.<br>
The MTC is <b>not</b> cyclic: it is <b>interrupt-driven</b>. It evaluates a condition only when one of its variables
<b>changes state</b>.</p>
<ol>
<li>The input board detects the state change of a sensor.</li>
<li>It generates an <b>interrupt</b> to the processor (CPU).</li>
<li>The processor identifies the changed variable and its new state.</li>
<li>It evaluates <b>only</b> the conditions that contain this variable.</li>
<li>For each true condition, it executes the actions of the statement.</li>
</ol>
<p><b>Example:</b> <code>SB1</code> goes to 1 → only the conditions that contain <code>SB1</code> are evaluated.</p>

<h3>2) Consequence: only a state change triggers an evaluation</h3>
<p><b>A condition is evaluated only on the state change of one of its active variables.</b><br>
A condition that is already true at rest therefore triggers <b>nothing</b>.</p>
<p>That is why:</p>
<ul>
<li>the program starts on the system flag <code>L0</code>, set to 1 at power-on (see <a href="#mtc-sys">System
variables</a>);</li>
<li>a step change happens on an <b>event</b>: state change of an input or a flag, end of a timer.</li>
</ul>

<h3>3) The internal variable queue (FIFO)</h3>
<p>A <b>statement</b> is a condition followed by its actions. When a statement changes a variable:</p>
<ul>
<li>an <b>external</b> variable (output YV, KA, HL…) is driven <b>at once</b>, then latched by the output board;</li>
<li>an <b>internal</b> variable (step, L, SA or E flag) is <b>not</b> changed at once: its new state is put in a
<b>FIFO queue</b> (First In, First Out).</li>
</ul>
<p>When all the conditions of the current event have been evaluated, the FIFO is <b>emptied in order of arrival</b>.
Each variable taken out causes in turn the evaluation of the conditions that contain it.</p>
<p><b>Purpose:</b> during one event, all statements are evaluated with <b>the same state</b> of the internal variables.</p>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Variable changed by a statement</th><th>Taken into account</th></tr>
<tr><td>Bit output (YV, KA, HL…)</td><td>at once</td></tr>
<tr><td>Sequence step (<code>1T5</code>)</td><td>delayed, through the FIFO</td></tr>
<tr><td>L or SA flag (set or reset)</td><td>delayed, through the FIFO</td></tr>
<tr><td>E flag: set</td><td>delayed, through the FIFO</td></tr>
<tr><td>E flag: reset (<code>\E100</code>)</td><td>at once and <b>passive</b> (no evaluation)</td></tr>
<tr><td>Associated flag <code>LT</code>, <code>LR</code>… reset by loading a value</td><td>at once and <b>passive</b></td></tr>
</table>
<p><b>Passive</b>: the variable changes state without causing the evaluation of the conditions that contain it.</p>

<h3>4) Example</h3>
<p>Sequence 1 is at step 5. When sensor <code>SQ5</code> arrives, we want to <b>light lamp HL1</b> and <b>go to step
6</b>. Three statements are written:</p>
<pre>1T5 &amp; SQ5     L100     stmt 1: stores the arrival of SQ5 in flag L100
1T5 &amp; L100    1T6      stmt 2: L100 at 1 → go to step 6
1T5 &amp; SQ5     HL1      stmt 3: lamp on</pre>
<p><b>Execution by the MTC:</b></p>
<ol>
<li><code>SQ5</code> goes to 1. The statements that contain SQ5 are evaluated: 1 and 3.</li>
<li>Statement 1: setting <code>L100</code> is put in the FIFO.</li>
<li>Statement 3: <code>HL1</code> is driven <b>at once</b> (external variable).</li>
<li>End of the SQ5 event. The FIFO is emptied: <code>L100</code> goes to 1 and statement 2 is evaluated.</li>
<li>Statement 2: the sequence is still at 1T5 and L100 = 1 → go to <code>1T6</code>.</li>
</ol>
<p><b>Result:</b> HL1 is lit and the sequence is at step 6.</p>
<p><b>Without the FIFO</b>, setting L100 would have moved the sequence to step 6 before statement 3 was evaluated. Condition
<code>1T5 &amp; SQ5</code> would then have been false, and <b>HL1 would never have been lit</b>.</p>

<h3>5) Power-on</h3>
<ul>
<li>All sequences are initialised to <b>step 0</b>, <b>passively</b>: the conditions that contain step 0 are not
evaluated.</li>
<li>The system sets flag <b>L0</b> to 1: this is where registers and outputs are initialised (statement <code>L0</code> …
<code>\L0</code>).</li>
<li><b>L</b> and <b>SA</b> flags are <b>kept</b> at power-off (battery-backed memory); <b>E</b> flags are reset.</li>
</ul>

<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Remember</b><br>
1) The MTC evaluates a condition only on the <b>state change</b> of one of its variables.<br>
2) <b>Outputs</b> are driven at once; <b>steps and flags</b> go through the FIFO.<br>
3) During one event, all statements are evaluated with <b>the same state</b> of the internal variables.</td></tr></table>
"""),

    ("mtc-actif", "MTC: active and passive variables", r"""
<p>This chapter completes <a href="#mtc-principe">How it works</a>: it shows which variables <b>trigger</b> the evaluation
of a condition.</p>
<h3>1) Definitions</h3>
<ul>
<li><b>Active</b> variable: its state change causes the evaluation of the conditions that contain it, directly (an input)
or through the FIFO (an L flag, a step).</li>
<li><b>Passive</b> variable: its value is read when the condition is evaluated, but its state change causes <b>no</b>
evaluation.</li>
</ul>
<p><b>Basic rule: each condition must contain at least one active variable.</b> Otherwise it is <b>never evaluated</b>,
and its actions are never executed.</p>
<h3>2) What is passive in a condition</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Passive item</th><th>Example</th></tr>
<tr><td>Bit output</td><td><code>YV1</code>, <code>\YV2</code></td></tr>
<tr><td><b>Negated</b> step</td><td><code>\2T0</code> (“sequence 2 is not at step 0”)</td></tr>
<tr><td><b>Negated</b> E flag</td><td><code>\E100</code></td></tr>
<tr><td>Numeric comparison</td><td><code>(R100&gt;50)</code></td></tr>
<tr><td>Any expression in square brackets</td><td><code>[SQ1 &amp; SQ2]</code></td></tr>
<tr><td>Associated flag reset by loading a value</td><td><code>LT1</code>, <code>LR100</code> (at load time)</td></tr>
</table>
<h3>3) Examples (PL/MTC manual)</h3>
<pre>SM1 &amp; [SQ1 &amp; SQ2]      HL1    evaluated only when SM1 changes state
[SQ1 &amp; SQ2]              HL3    NEVER evaluated: no active variable
YV1 &amp; \E100 &amp; [SQ1]     HL4    NEVER evaluated: output, negated E, brackets, all passive</pre>
<p>The <a href="#check">code check</a> reports this last case: <i>“Condition without an active variable: it will never be
evaluated”</i>.</p>
<p><b>Use of brackets:</b> read the state of SQ1 and SQ2 without their state changes triggering the statement. Only SM1
triggers it.</p>
<h3>4) Comparisons and numeric variables of NM boards</h3>
<p>A comparison is always passive. For a hardware numeric variable (NM board: <code>DC1</code>, <code>DP1</code>…):</p>
<ul>
<li>the variable on the <b>left</b> of the operator is <b>read again from the board</b>;</li>
<li>the variable on the <b>right</b> uses the last value read (memory image).</li>
</ul>
<p><b>Example:</b> <code>SQ4 &amp; (R500&lt;DT5)</code> uses the image value of DT5.</p>
<h3>5) Reacting to an error reset: flag L4</h3>
<p>Resetting an E flag is passive: a condition <code>\E401</code> alone is therefore never evaluated.</p>
<p>To handle the disappearance of an error, the system provides flag <b>L4</b>:</p>
<ul>
<li>L4 is set to 1 when an error is set;</li>
<li>when an error is reset, L4 is reset then set again <b>through the FIFO</b> (once per event). This state change causes
the evaluation of the conditions that contain L4.</li>
</ul>
<pre>\E100 &amp; L4       \HL1       turns HL1 off when E100 drops to 0</pre>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Remember</b><br>
1) Only the state change of an <b>active</b> variable causes the evaluation of a condition.<br>
2) Outputs, negated steps, negated E flags, comparisons and brackets are <b>passive</b>.<br>
3) A condition without an active variable is <b>never</b> evaluated.</td></tr></table>
"""),

    ("mtc-seq", "MTC: sequences and steps (grafcet)", r"""
<p>The MTC implements grafcets with <b>sequences</b>. Each sequence is a variable with several states: its
<b>steps</b>.</p>
<h3>1) Sequences and steps</h3>
<ul>
<li><b>100 sequences</b> (<code>0T</code> to <code>99T</code>) of <b>100 steps</b> each (<code>0T0</code> to
<code>99T99</code>). The <b>sequence</b> is declared (<code>1T</code>), not each step.</li>
<li>A sequence is at <b>only one step at a time</b>. Activating a step (<code>1T5</code>) deactivates the previous step of
the same sequence.</li>
<li>You can go back or jump to any step (<code>1T0</code>, <code>1T12</code>).</li>
<li>A step <b>is not reset</b>: <code>\1T5</code> is an error. To leave a step, another one is activated.</li>
<li>Activating a step goes through the <b>FIFO</b>: the conditions containing the new step are evaluated after the end of
the current event (see <a href="#mtc-principe">How it works</a>).</li>
<li>At power-on, all sequences are at step 0, passively.</li>
</ul>
<p><b>Example:</b></p>
<pre>1T2 &amp; SQ3      1T3      step 2 + sensor SQ3 → go to step 3
1T3            YV1      at step 3, solenoid valve YV1 at 1</pre>
<h3>2) Parallelism and synchronisation</h3>
<p>Parallelism is obtained with <b>several sequences</b>. They synchronise through their conditions.</p>
<p><b>Example:</b> <code>1T1 &amp; \2T0 → 1T2</code>: sequence 1 goes to step 2 if sequence 2 is no longer at step 0.</p>
<p><b>Caution:</b> <code>\2T0</code> is passive (negated step). Another active variable is needed in the condition, here
step <code>1T1</code>.</p>
<h3>3) Forcing</h3>
<p>A step can be activated by a statement that quotes no step of its sequence: this is <b>forcing</b>.</p>
<p><b>Example:</b> <code>L50 &amp; SB2 → 1T0</code> (return to the initial step by a push-button).</p>
<p>On the grafcet, forcing is marked by <code>↯</code> and a purple bar.</p>
<h3>4) From code to grafcet</h3>
<p>The MTC has no notion of “transition”: there are only “condition → actions” statements. MTC Notepad interprets them as
follows:</p>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>In the code</th><th>On the grafcet</th></tr>
<tr><td>Statement whose condition quotes <code>1T3</code> and one of whose actions is <code>1T4</code></td><td><b>Transition</b>
from step 3 to step 4. The <b>receptivity</b> is the rest of the condition</td></tr>
<tr><td>Other actions of this statement (<code>YV1</code>, <code>R100=0</code>…)</td><td>Actions of the step (box on the
right), with their condition if it goes beyond the step</td></tr>
<tr><td>Several statements leaving the same step</td><td><b>OR divergence</b></td></tr>
<tr><td>Statement activating several steps, or condition quoting several steps in AND</td><td>Double line (AND divergence /
convergence), as written in the code</td></tr>
<tr><td>Activation of a step located higher up</td><td>Blue return line</td></tr>
</table>
<p><b>Caution:</b> since a sequence has only one active step, a condition requiring two steps <b>of the same sequence</b>
is never true. The code check reports it. Real parallelism uses several sequences.</p>
<h3>5) Anomaly colours</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Colour</th><th>Meaning</th></tr>
<tr><td>Orange</td><td>step unreachable from step 0</td></tr>
<tr><td>Red</td><td>step without an outgoing transition (blocked sequence)</td></tr>
<tr><td>Yellow</td><td>step quoted in a condition but never activated</td></tr>
</table>
<p>These cases are almost always leftovers of changes or numbering mistakes.</p>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Remember</b><br>
1) A sequence is at <b>one step at a time</b>; it moves on by activating another step.<br>
2) A step is never reset; its activation goes through the FIFO.<br>
3) Parallelism is done with <b>several sequences</b>, synchronised through their conditions.</td></tr></table>
"""),

    ("mtc-temps", "MTC: timers, counters and registers", r"""
<p>This chapter describes the <b>numeric</b> variables of the MTC: registers, timers, delayed inputs.</p>
<h3>1) Registers (R0 to R999)</h3>
<ul>
<li>1000 registers. Range: <b>−999999.999 to +999999.999</b>.</li>
<li>The value is stored as an integer: it is <b>rounded to the declared number of decimals</b> (3 by default).
<br><b>Example:</b> <code>R100[.1]</code> then <code>R100=2.5/2</code> → R100 is 1.2.</li>
<li>An overflowing calculation gives <b>−2147483.648</b> and sets error flag <b>E004</b>.</li>
<li><b>Associated flag LR</b> (declaration <code>R450/LR450</code>): <b>LR = 1 when the register is ≤ 0</b>, 0 when it is
&gt; 0. Resetting LR is immediate; setting it goes through the FIFO.</li>
</ul>
<p><b>Use of LR:</b> build a <b>down-counter</b>. The register is loaded with the number of parts, decremented for each
part; LR goes to 1 at zero and triggers what follows (see <a href="#mtc-recettes">Classic recipes</a>).</p>
<h3>2) Software timers (DT0 to DT255)</h3>
<ul>
<li>256 <b>down-counting</b> timers, declared in pairs <code>DT1/LT1</code>.</li>
<li><code>DT1</code> holds the remaining time; <code>LT1</code> goes to 1 when it reaches 0.</li>
<li>Value in <b>seconds</b>: <code>DT1=5.2</code> = 5.2 s. Counted down in steps of <b>10 ms</b>. Maximum 999999.999.</li>
</ul>
<p><b>Example:</b></p>
<pre>1T3 &amp; SQ4      DT1=2.5     in position: start a 2.5 s timer
1T3 &amp; LT1      1T4         end of timer: go to step 4</pre>
<ul>
<li>Loading <code>DT1</code> resets <code>LT1</code> <b>passively</b> (no evaluation). Loading and testing can therefore be
written <b>in the same step</b>, as above. The compiler invisibly adds <code>(\LT1)</code> before the load.</li>
<li><code>DT1</code> can be read in a comparison (passive) to know the remaining time.</li>
<li>Measuring an elapsed time: <code>DT1=1000</code> at the start, then <code>R200=1000-DT1</code> at the end.</li>
</ul>
<h3>3) Delayed input: <code>SQ1(1.5)</code></h3>
<p>The condition is evaluated <b>1.5 s after</b> the input reaches the required state, <b>only if it still has that
state</b> at that moment.</p>
<ul>
<li><b>Non-latched</b> delay: a shorter pulse is ignored.</li>
<li>Delay in seconds: constant, register or expression. <b>Example:</b> <code>SQ1(2.5*R150)</code>.</li>
<li>The <b>other variables</b> of the condition are only read at the end of the delay; their state in between is
ignored.</li>
<li><b>Only one delayed input per condition.</b> Each one uses two L flags internally, allocated by the compiler (no
declaration needed).</li>
</ul>
<h3>4) Hardware input delays</h3>
<p>Performed by the input board, with no load on the processor, through a declaration <b>restrictor</b>:</p>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Restrictor</th><th>Effect</th></tr>
<tr><td><code>SQ3[DY1=100]</code></td><td>on-delay (ms)</td></tr>
<tr><td><code>[DY2=…]</code></td><td>off-delay (ms)</td></tr>
<tr><td><code>[DY3=…]</code></td><td>delay on both changes (ms)</td></tr>
<tr><td><code>[DB=…]</code></td><td>debounce (ms)</td></tr>
</table>
<p><b>Mind the units:</b> seconds for <code>DT</code> and delayed inputs, <b>milliseconds</b> for <code>DY</code> and
<code>DB</code>.</p>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Remember</b><br>
1) A register value is rounded to the declared number of decimals.<br>
2) <code>DT</code> counts down the remaining time; <code>LT</code> goes to 1 at the end. Loading resets LT without
evaluation.<br>
3) A delayed input requires the state <b>at the end</b> of the delay; only one per condition.</td></tr></table>
"""),

    ("mtc-decl", "MTC: declarations, addresses and restrictors", r"""
<p>The declarations part links each variable <b>name</b> to a hardware <b>address</b> or a memory area.</p>
<p>Format: <code>Name[restrictors] ⇥ Address ⇥ Comment</code> (⇥ = tab). The compiler converts names to <b>upper
case</b>.</p>
<h3>1) Addresses</h3>
<p>An address is written <code>board/type/index</code>.</p>
<p><b>Examples:</b></p>
<ul>
<li><code>32/BI/06</code> = board <b>32</b>, type <b>BI</b> (bit input), index <b>06</b>;</li>
<li><code>136/BO/30</code> = bit output (BO);</li>
<li><code>0/PIO/00</code> = PIO board (MTC88).</li>
</ul>
<p>Address ranges by model:</p>
<ul>
<li>MTC86: BI boards numbered 32 to 40 (index 0 to 31);</li>
<li>MTC88: PIO 0 to 31 (index 0 to 15);</li>
<li>MTC90: inputs on board 1, outputs on board 0 (index 0 to 23); SIO extension: inputs on board 7 (0 to 23), outputs on
board 6 (0 to 23) — see <a href="#mtc90-wiring">MTC90 wiring</a>.</li>
</ul>
<p>Two variables at the <b>same address</b> are an error (except NM addresses).</p>
<h3>2) Multiple names and declarations without address</h3>
<ul>
<li>A name can hold two: <code>DT1/LT1</code> (value + associated flag), <code>R450/LR450</code>, or a literal name
<code>L200/HOME</code> (flag L200 is also called HOME).</li>
<li><b>Position switch</b>: <code>SA1:0</code>, <code>SA1:1</code>, <code>SA1:3</code>… (or <code>SM8:1</code>) are
<b>separate variables</b>, one per position, each with its own address. <code>SA1</code> and <code>SA1:0</code> are two
different variables.</li>
<li>Declaration <b>without address</b>: <code>TOTAL ⇥ REGISTER</code> or <code>TEMP ⇥ LOGICAL</code>. The compiler allocates
a free register or flag.</li>
</ul>
<h3>3) Restrictors</h3>
<p>A restrictor, written in square brackets after the name, specifies how the variable behaves.</p>
<p><b>Example:</b> <code>R120[.1 &lt;500 &gt;0 S]</code> = register shown with 1 decimal, entry limited from 0 to 500,
product setting.</p>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Variable</th><th>Restrictor</th><th>Effect</th></tr>
<tr><td rowspan="6">Register</td><td><code>.n</code></td><td>number of decimals (0 to 3)</td></tr>
<tr><td><code>&lt;v</code> / <code>&gt;v</code></td><td>maximum / minimum value accepted on entry</td></tr>
<tr><td><code>S</code></td><td><b>product setting</b> register (saved / reloaded with the product)</td></tr>
<tr><td><code>MS</code></td><td><b>machine setting</b> register (independent of the product)</td></tr>
<tr><td><code>R</code> / <code>RT</code></td><td>“reportable” / report trigger to the supervisor</td></tr>
<tr><td><code>P</code></td><td>protected against keyboard entry</td></tr>
<tr><td>SA flag</td><td><code>S</code>, <code>P</code></td><td>setting (sent to the supervisor on entry); protected</td></tr>
<tr><td>E flag</td><td><code>[1]</code> <code>[2]</code> <code>[3]</code></td><td>priority: 1 = machine <b>stopped</b> by a fault;
2 = automatic cycle stopped by an external cause (<b>waiting</b>); 3 = <b>warning</b></td></tr>
<tr><td rowspan="5">Input</td><td><code>DB=ms</code></td><td>debounce (0 to 32767 ms)</td></tr>
<tr><td><code>DY1</code>, <code>DY2</code>, <code>DY3</code></td><td>on-delay, off-delay, both (ms)</td></tr>
<tr><td><code>N</code>, <code>TTL</code></td><td>Namur or TTL input (instead of a dry contact)</td></tr>
<tr><td><code>DI</code></td><td>enables hardware diagnostics</td></tr>
<tr><td><code>SDP=n</code></td><td>the input is a button of the software panel (SDP), n = 0 to 9</td></tr>
</table>
<p>The <code>S</code>, <code>MS</code>, <code>R</code> and <code>RT</code> restrictors of a register are <b>mutually
exclusive</b>. The code check verifies each restrictor according to the variable type.</p>
<h3>4) Variables with an associated flag</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Numeric variable</th><th>Associated flag</th></tr>
<tr><td><code>DT</code> (timer)</td><td><code>LT</code>: 1 when the value is zero</td></tr>
<tr><td><code>R</code> (register)</td><td><code>LR</code>: 1 when the value is ≤ 0</td></tr>
<tr><td><code>DP</code>, <code>DV</code>, <code>DB</code>, <code>DQ</code>, <code>AL</code> (NM variables)</td><td><code>LP</code>,
<code>LV</code>, <code>LB</code>, <code>LQ</code>, <code>LL</code></td></tr>
</table>
<p>The flag number must be that of the variable: <code>DT14/LT15</code> is an error (“Wrong associated flag”).</p>
<h3>5) Usual names</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Inputs</th><th>Outputs</th></tr>
<tr><td><b>SQ</b> position sensor, <b>SM</b> manual selector, <b>SB</b> push-button, <b>SP</b> pressure switch,
<b>SL</b> level sensor</td><td><b>YV</b> solenoid valve, <b>KA</b> relay, <b>KM</b> contactor, <b>HL</b> lamp</td></tr>
</table>
<p>These prefixes are labelling conventions: for the controller, only the address matters.</p>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Remember</b><br>
1) Declaration = name, tab, <code>board/type/index</code> address, tab, comment.<br>
2) Two variables at the same address are an error; <code>SA1</code> and <code>SA1:0</code> are two variables.<br>
3) The associated flag has the same number as its variable (<code>DT1/LT1</code>).</td></tr></table>
"""),

    ("mtc-sys", "MTC: system variables", r"""
<p>System variables are reserved for the MTC executive (version 5.2 according to the manual). The compiler knows them
without declaration: <code>L0</code> to <code>L25</code>, <code>E0</code> to <code>E26</code>,
<code>R0 R1 R10 R17 R18 R19 R20 R253</code>.</p>
<h3>1) System logic flags</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Flag</th><th>Role</th></tr>
<tr><td><b>L0</b></td><td><b>Initialisation</b> flag: set to 1 by the system at power-on. Used to initialise registers and
outputs, then reset (<code>\L0</code>).</td></tr>
<tr><td><b>L1</b> / <b>L2</b></td><td>Keyboard change of a register R1 to R999 (L1), or of R0 (L2).<br>
<b>Example:</b> <code>L1 &amp; (R100&gt;100)</code> = value above 100 entered in R100.</td></tr>
<tr><td><b>L4</b></td><td>At least one E flag is set. Also used to handle the reset of an error (<code>\E100 &amp; L4</code>)
— see <a href="#mtc-actif">Active and passive variables</a>.</td></tr>
<tr><td><b>L5</b></td><td>1 Hz flasher (1 s at 1, 1 s at 0).</td></tr>
<tr><td><b>L7</b> / <b>L12</b></td><td>Inhibits <b>sending</b> (L7) or <b>display</b> (L12) of E error messages.</td></tr>
<tr><td><b>L8</b></td><td>A keyboard key has been pressed (stays at 1).</td></tr>
<tr><td><b>L9</b></td><td>A negative value has been loaded into a register that has an LR flag.</td></tr>
<tr><td><b>L11</b></td><td>A message has just been sent (used with the MWQ routine).</td></tr>
<tr><td><b>L13</b> to <b>L15</b></td><td>Enable scanning of keyboards and matrix modules.</td></tr>
<tr><td><b>L16</b></td><td><b>Entry lock</b>: no more keyboard entry into registers and SA flags (an attempt sets E23).
Changes through the serial link remain possible.</td></tr>
<tr><td><b>L17</b></td><td><b>Immediate</b> flag: set without going through the FIFO, reset at the end of each event.
Allows start / stop with a single button (see <a href="#mtc-recettes">Recipes</a>).</td></tr>
<tr><td><b>L19</b></td><td>Enables the <b>FIFO trace</b>: the history of sets / resets of internal variables is recorded
and can be viewed in the MTC Diagnostics menu. Enable it at the start of the automatic cycle to analyse a fault.</td></tr>
</table>
<h3>2) System registers and error flags</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Variable</th><th>Role</th></tr>
<tr><td><b>R1</b></td><td>Processor idle time (CPU load indicator).</td></tr>
<tr><td><b>R10</b></td><td>Serial link mode and speed (<code>R10 = m bbbbb</code>).</td></tr>
<tr><td><b>R18</b> / <b>R19</b></td><td>Date (yymmdd) / time (hhmmss).</td></tr>
<tr><td><b>R20</b> / <b>R253</b></td><td>Node name (4 coded characters) / machine number, for the SKFNET network.</td></tr>
<tr><td><b>E4</b></td><td>Overflow in a calculation.</td></tr>
</table>
<p><b>Caution:</b> these numbers are those of the 5.2 executive manual. Check them against the machine's executive before
relying on them in a critical case.</p>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Remember</b><br>
1) <b>L0</b> = power-on initialisation, to be reset after use.<br>
2) <b>L4</b> handles the disappearance of an error; <b>L5</b> is a 1 Hz flasher.<br>
3) <b>L19</b> enables the FIFO trace, a diagnostic tool of the Diagnostics menu.</td></tr></table>
"""),

    ("mtc-recettes", "MTC: classic recipes", r"""
<p>Common writing patterns in production programs, with their rationale.<br>
Columns: condition ⇥ action ⇥ comment.</p>
<h3>1) Power-on initialisation</h3>
<pre>L0         R253=87654       machine number
           R100=1000        initial values
           \L0              L0 is used only once</pre>
<p><b>Purpose:</b> give registers and outputs a known state at start-up.</p>
<h3>2) Timer within a step</h3>
<pre>1T1        DT1=2            load 2 s (LT1 reset)
1T1 &amp; LT1  1T2              2 s later: next step</pre>
<p>The <code>LT1</code> test is in the same step as the load. This works because resetting LT1 by the load is
<b>passive</b>.</p>
<h3>3) Down-counter</h3>
<pre>1T2        R450=R450-1      decrement on each pass
1T2 &amp; LR450  HL1             LR450 = 1 when R450 ≤ 0</pre>
<p><b>Purpose:</b> trigger an action after a number of parts loaded in R450.</p>
<h3>4) Start / stop with a single button (immediate flag L17)</h3>
<pre>SH1 &amp; \HL1          HL1
                    L17
SH1 &amp; HL1 &amp; \L17    \HL1</pre>
<p><b>Problem:</b> an output is driven at once. On the same press of SH1, the second statement would read HL1 already at
1 and switch it off immediately.</p>
<p><b>Solution:</b> L17 is set at once by the first statement and reset at the end of the event. During this event,
<code>\L17</code> is false and blocks the second statement.</p>
<p><b>Result:</b> one press out of two switches HL1 on, the other switches it off.</p>
<h3>5) Flashing</h3>
<pre>L5         HL1
\L5        \HL1</pre>
<p>L5 is the 1 Hz system flasher.</p>
<h3>6) Fault handling</h3>
<pre>SP25         E104           “low pressure” fault
\SP25        \E104
E104         \YV10          the actuator concerned is switched off
\E104 &amp; L4   1T0            handling of the fault disappearing (through L4)</pre>
<p><code>\E104</code> alone is passive: L4 provides the event that causes the evaluation.</p>
<h3>7) Monitoring with a delayed input</h3>
<pre>SQ12(3)    E105             SQ12 at 1 for 3 s without interruption: fault</pre>
<p>If SQ12 drops before 3 s, nothing happens (non-latched delay).</p>
<h3>8) Calculation and routine call</h3>
<pre>1T4        R485=R163*20.45/1000
           CALLI_CVDA       routine supplied by the system (conversion)</pre>
<ul>
<li>Inline call: <code>CALLI_NAME(inputs ; outputs)</code>.</li>
<li>Background call: <code>CALLA_NAME</code>.</li>
<li>Function in a calculation: <code>R101=SIN(R100;E100)</code>.</li>
<li>The character between <code>CALLI</code> and the name can be anything but a space; <code>_</code> by custom.</li>
</ul>
<p>The MTC80 accepts neither multiplication / division nor routine calls: see
<a href="#mtc8086-diff">MTC80 and MTC86: differences</a>.</p>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Remember</b><br>
1) Initialise on <b>L0</b>, then reset L0.<br>
2) Loading and testing a timer can be in the same step.<br>
3) An output is driven at once: think of L17 when the same statement reads and writes the output.</td></tr></table>
"""),

    ("mtc-debug", "MTC: why does my condition not fire?", r"""
<p>Checklist for when an expected action is not executed, in order of likelihood. Most cases are explained by the
<b>event-driven</b> operation of the MTC (see <a href="#mtc-principe">How it works</a>).</p>
<h3>1) Causes related to evaluation</h3>
<ol>
<li><b>No active variable</b>: the condition contains only outputs, negated E flags, negated steps, comparisons or
brackets. It is never evaluated. The <a href="#check">code check</a> reports it.</li>
<li><b>No state change</b>: a condition is evaluated only on the state change of one of its active variables. If
everything is already true, an event is missing: go through a flag, an input or a step.</li>
<li><b>Step already left</b>: the condition quotes <code>1T5</code> but the sequence is already at the next step.
Activating a step goes through the FIFO: during the current event, statements are evaluated with the <b>old</b>
step.</li>
<li><b>E flag reset</b>: the reset is passive. A condition waiting for <code>\E100</code> alone is never evaluated. Write
<code>\E100 &amp; L4</code>.</li>
<li><b>Order of statements</b>: for <b>external</b> variables (outputs), driven at once, the writing order matters. For
<b>internal</b> variables (flags, steps), the FIFO order applies.</li>
</ol>
<h3>2) Causes related to timers and values</h3>
<ol start="6">
<li><b>Delayed input dropped</b>: <code>SQ1(1.5)</code> requires the state <b>at the end</b> of the 1.5 s. A bounce or a
short pulse cancels the evaluation.</li>
<li><b>Two delayed inputs</b> in one condition: not allowed, only one.</li>
<li><b>Rounded value</b>: a register with 0 decimals turns <code>R100=2.5/2</code> into 1. A comparison
<code>(R100=1.25)</code> is then never true. Check the <code>[.n]</code> restrictor.</li>
</ol>
<h3>3) Causes related to stored state</h3>
<ol start="9">
<li><b>Flags kept at power-off</b>: L and SA flags keep their state (battery-backed memory), E flags are reset. A
“stuck” state after a restart often comes from an L or SA flag left at 1.</li>
<li><b>Step never activated or unreachable</b>: see the grafcet colours (F9). Yellow = step quoted but never activated;
orange = step unreachable from step 0.</li>
</ol>
<h3>4) Method in MTC Notepad</h3>
<ol>
<li>Select the variable of the expected action.</li>
<li>Right-click &gt; <b>References</b>: where it is <b>written</b> (red) and where it is <b>read</b>.</li>
<li>For each statement that writes it, identify the active variable that triggers it.</li>
<li>On the machine, enable the FIFO trace (<b>L19</b>) and look at the MTC Diagnostics menu.</li>
</ol>
<p>A variable read everywhere but never written, or the reverse, is the first suspect.</p>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Remember</b><br>
1) No evaluation without a <b>state change</b> of an active variable.<br>
2) During one event, steps and flags keep their <b>old</b> state (FIFO).<br>
3) L and SA flags are kept at power-off, E flags are cleared.</td></tr></table>
"""),

    ("mtc-diag", "Check messages: what they mean", r"""
<p>Each message of the <a href="#check">code check</a>, with its meaning and the usual fix.</p>
<h3>1) General messages</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Message</th><th>Meaning</th><th>Fix</th></tr>
<tr><td>Condition without an active variable</td><td>No variable of the condition can cause its evaluation (output, negated
E, negated step, comparison, brackets).</td><td>Add an active variable (input, flag, step).</td></tr>
<tr><td>Step used in a condition but never activated</td><td>No statement executes <code>kTn</code>. The statement quoting
it is never executed.</td><td>Add the missing transition, or delete the useless statement.</td></tr>
<tr><td>A step cannot be reset</td><td><code>\1T5</code> does not exist: a sequence is always at one step.</td><td>Activate
another step.</td></tr>
<tr><td>An input cannot be driven</td><td>An action (<code>SQ1</code>) targets a physical input.</td><td>Check the address:
BI input or BO output?</td></tr>
<tr><td>Undeclared variable</td><td>The name is in no declaration: typing error, or comment text read as a
variable.</td><td>Correct the name; for a comment, check the tab.</td></tr>
<tr><td>Text after the expression (comment without a tab?)</td><td><code>R240=R174+400 FOR WHEEL</code>: the text follows the
expression after a single space.</td><td>Put a <b>tab</b> before the comment.</td></tr>
<tr><td>Missing operator before “X”</td><td>Two operands follow each other (<code>R1=R2 R3</code>).</td><td>Add
<code>+ - * /</code> or correct.</td></tr>
<tr><td>Condition without action (operator forgotten at end of line?)</td><td>The condition ends without an action: an
<code>&amp;</code> or <code>#</code> may be missing at the end of the line.</td><td>Complete the condition or add the
action.</td></tr>
<tr><td>Wrong associated flag</td><td><code>DT14/LT15</code>: the flag must have the same number (<code>LT14</code>).</td>
<td>Correct the declaration.</td></tr>
<tr><td>Address already used by …</td><td>Two names for the same input or output.</td><td>Keep only one name, unless
intended (NM addresses).</td></tr>
<tr><td>Undeclared / unknown routine</td><td>Call of <code>CALLI_NAME</code> without <code>USER:NAME(...)</code>. A routine
supplied by the system may not be declared in the file.</td><td>Declare the routine, or add its name to the “words never
to report”.</td></tr>
<tr><td>Wrong arguments for …</td><td>The number of inputs or outputs differs from the <code>USER:</code>
declaration.</td><td>Align the call with the declaration.</td></tr>
<tr><td>Index out of range</td><td>R, L, E: 0 to 999; SA: 0 to 99; DT: 0 to 255.</td><td>Correct the number.</td></tr>
<tr><td>Variable declared but never used</td><td>Information: spare variable, or leftover of a change.</td><td>Keep (spare)
or delete. A LIBRE / RESERVE description hides the information.</td></tr>
<tr><td>R255: expected format DDMMYY or DDMMYY.NNN</td><td>The revision (R255) does not follow the date (+ number)
convention.</td><td><b>Example:</b> <code>211026</code> or <code>211026.001</code>. Some old programs only have the
date.</td></tr>
</table>
<h3>2) Series-specific messages</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>Message</th><th>Meaning</th><th>Fix</th></tr>
<tr><td>MTC80: a negated step … / “\” before a parenthesis …</td><td>The MTC80 compiler accepts neither the negation of a
step nor of a bracket.</td><td>Rewrite with intermediate flags.</td></tr>
<tr><td>MTC80: a compare … / decimal number … / only accepts + and -</td><td>The MTC80 computes with integers (± 999999),
without multiplication, division or comparison in a condition.</td><td>See <a href="#mtc8086-diff">MTC80 and MTC86:
differences</a>.</td></tr>
<tr><td>MTC80: write the call CALLI(NAME)</td><td>On an MTC80, routine parameters go through agreed registers.</td>
<td>Write <code>CALLI(NAME)</code>.</td></tr>
<tr><td>… above the maximum of an MTCxx</td><td>Warning: a controller capacity is exceeded (declarations, sequences,
steps, flags, boards…).</td><td>Check the layout; group or remove variables.</td></tr>
<tr><td>Step …: 100 steps at most per sequence</td><td>Step number above 99.</td><td>Renumber.</td></tr>
<tr><td>MTC90: unknown board / index above …</td><td>Input / output address that does not exist on an MTC90 (inputs on
boards 1 and 7, outputs on boards 0 and 6).</td><td>See <a href="#mtc90-wiring">MTC90 wiring</a>.</td></tr>
</table>
"""),

    ("mtc-style", "Writing a maintainable MTC program", r"""
<p>Rules drawn from the analysis of production programs, old ones included, and from what saves time when
troubleshooting.</p>
<h3>1) Layout</h3>
<ol>
<li><b>A tab before each comment.</b> Text attached to the action with a single space is, at best, ignored by the
compiler; at worst, read as a variable. Two tabs after a condition announce a comment (“condition ⇥⇥ text”).</li>
<li><b>Comment lines start with <code>/</code>.</b> To disable code, comment it out <b>with an explanatory sentence</b>.
Otherwise the next person will not know whether it was abandoned or forgotten.</li>
<li><b>Section titles</b>: <code>/ ***** EVENTS *****</code> in the program. The program outline uses them for
navigation.</li>
</ol>
<h3>2) Traceability</h3>
<ol start="4">
<li><b>Keep the history up to date</b>: date, initials, nature of the change.</li>
<li><b>Update R255</b> at each version (<code>DDMMYY</code> or <code>DDMMYY.NNN</code>). This tells which program is loaded
in which machine.</li>
<li><b>Before working on the machine</b>: record the setting registers and SA flags (<b>SA / R readings</b>,
Ctrl+Shift+R), then compare after the job.</li>
</ol>
<h3>3) Declarations</h3>
<ol start="7">
<li><b>Declare everything</b>, with a useful comment: “cutting arm low position”, not “SQ12”.</li>
<li><b>Sort declarations by address.</b> The mnemonics table lets you check this order and shows free addresses.</li>
<li><b>One variable, one role.</b> Do not reuse a “temporary” L flag for two functions. A flag written in two unrelated
places is the most frequent cause of faults: check it with the cross references.</li>
</ol>
<h3>4) Sequences and conditions</h3>
<ol start="10">
<li><b>Start each sequence at step 0</b>, with an explicit start condition. Number the steps in cycle order, leaving free
numbers for additions.</li>
<li><b>One condition = one idea.</b> Split very long conditions into named intermediate flags. Break lines before or after
an operator.</li>
<li><b>Mind the units</b>: seconds for <code>DT</code> and delayed inputs, milliseconds for <code>DB</code> and
<code>DY</code>.</li>
</ol>
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Remember</b><br>
1) Tab before each comment; disabled code = <b>explained</b> comment.<br>
2) History and R255 up to date at each change.<br>
3) One variable, one role; check with the cross references.</td></tr></table>
"""),
]


def _insert_after(lst, anchor, new):
    pos = [a for a, _, _ in lst].index(anchor) + 1
    lst[pos:pos] = new


_insert_after(_FR, "grammar", _TECH_FR)
_insert_after(_EN, "grammar", _TECH_EN)

# --- Pages d'utilisation : help_use.py ; compilation : help_compile.py. _FR / _EN ci-dessus ne contiennent plus que
# « grammar » et les pages techniques (mtc-*).
import help_use  # noqa: E402
from help_compile import COMPILE_FR as _COMPILE_FR, COMPILE_EN as _COMPILE_EN  # noqa: E402

_USE = {"fr": help_use.groups("fr", _COMPILE_FR), "en": help_use.groups("en", _COMPILE_EN)}
# 1.13.0 : chapitre « Automate MTC90 » (help_mtc90.py), après la compilation
from help_mtc90 import MTC90_FR as _MTC90_FR, MTC90_EN as _MTC90_EN  # noqa: E402
from help_mtc8086 import MTC8086_FR as _MTC8086_FR, MTC8086_EN as _MTC8086_EN  # noqa: E402
for _code, _p90, _p86 in (("fr", _MTC90_FR, _MTC8086_FR), ("en", _MTC90_EN, _MTC8086_EN)):
    _keys = [k for k, _p in _USE[_code]]
    _USE[_code].insert(_keys.index("compile") + 1, ("mtc90", _p90))
    _USE[_code].insert(_keys.index("compile") + 1, ("mtc8086", _p86))     # MTC80 / MTC86 avant le MTC90


def _tech(lst):
    return [x for x in lst if x[0] == "grammar" or x[0].startswith("mtc-")]


_FR = [p for _k, pages in _USE["fr"] for p in pages] + _tech(_FR)
_EN = [p for _k, pages in _USE["en"] for p in pages] + _tech(_EN)
_TEXTS = {"fr": _FR, "en": _EN}


def help_html(lang):
    """Page d'aide complète (sommaire + sections) dans la langue demandée."""
    sections = _TEXTS.get(lang) or _TEXTS["en"]
    toc = " &nbsp;|&nbsp; ".join(f'<a href="#{anchor}">{title}</a>' for anchor, title, _b in sections)
    parts = [f'<p style="line-height:150%">{toc}</p><hr>']
    for anchor, title, body in sections:
        parts.append(f'<a name="{anchor}"></a><h2>{title}</h2>{body}')
    return "\n".join(parts)


# --- Présentation en pages (fenêtre d'aide à sommaire : help_view.py) ---
_UI = {
    "fr": {
        "group_use": "Utiliser MTC Notepad",
        "group_tech": "Comprendre le MTC",
        "group_compile": "Compilation",
        "group_mtc90": "Automate MTC90",
        "group_mtc8086": "Automates MTC80 / MTC86",
        "group_start": "Prise en main",
        "group_read": "Lire et naviguer",
        "group_edit": "Modifier et enregistrer",
        "group_analyse": "Analyser le programme",
        "group_print": "Imprimer et exporter",
        "group_setup": "Réglages et raccourcis",
        "search": "Rechercher dans toute l'aide…",
        "prev": "◀ Page précédente",
        "next": "Page suivante ▶",
        "page": "Page {n} / {total}",
        "found": "{n} page(s) contiennent « {text} »",
        "none": "Aucune page ne contient « {text} ».",
        "all": "{n} pages",
        "close": "Fermer",
    },
    "en": {
        "group_use": "Using MTC Notepad",
        "group_tech": "Understanding the MTC",
        "group_compile": "Compilation",
        "group_mtc90": "MTC90 controller",
        "group_mtc8086": "MTC80 / MTC86 controllers",
        "group_start": "Getting started",
        "group_read": "Reading and navigating",
        "group_edit": "Editing and saving",
        "group_analyse": "Analysing the program",
        "group_print": "Printing and exporting",
        "group_setup": "Settings and shortcuts",
        "search": "Search the whole help…",
        "prev": "◀ Previous page",
        "next": "Next page ▶",
        "page": "Page {n} / {total}",
        "found": "{n} page(s) contain “{text}”",
        "none": "No page contains “{text}”.",
        "all": "{n} pages",
        "close": "Close",
    },
}


def help_ui(lang):
    """Libellés de la fenêtre d'aide (anglais si la langue n'est pas prévue)."""
    return _UI.get(lang) or _UI["en"]


def _short_title(title):
    """Retire le préfixe « MTC : » des titres techniques (le groupe l'indique déjà)."""
    for prefix in ("MTC : ", "MTC: "):
        if title.startswith(prefix):
            return title[len(prefix):]
    return title


def help_groups(lang):
    """Aide découpée en groupes de pages : [(titre du groupe, [(ancre, titre, html), ...]), ...]."""
    ui = help_ui(lang)
    code = lang if lang in _USE else "en"
    out = [(ui.get("group_" + key, key), pages) for key, pages in _USE[code] if pages]
    tech = [(a, _short_title(t), b) for a, t, b in (_TEXTS.get(lang) or _TEXTS["en"])
            if a == "grammar" or a.startswith("mtc-")]
    out.append((ui["group_tech"], tech))
    return out
