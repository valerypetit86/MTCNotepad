"""
Aide « Automate MTC90 » (1.13.0) : ce qu'il faut savoir sur le MTC90, d'après le manuel utilisateur LMT
(« MTC90 User Manual », 1993-06-16, R. Gunnarsson) et l'expérience du service (injection, défaut watchdog).

Groupe de pages du sommaire de l'aide, ouvert aussi par Aide > Automate MTC90.
"""

_NOTE = '<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td>{}</td></tr></table>'
_WARN = '<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#FFF4CE"><tr><td>{}</td></tr></table>'
_TABLE = '<table border="1" cellspacing="0" cellpadding="4" width="100%">'

# voyants de la face avant, de gauche à droite : Watchdog, Monitor, Error, Slave, Run
_ON, _OFF, _BLINK = "●", "○", "✳"


def _leds(w, m, e, s, r):
    return "".join(f'<td align="center"><b>{x}</b></td>' for x in (w, m, e, s, r))


MTC90_FR = [
    ("mtc90", "Le MTC90 en bref", r"""
<p>Le <b>MTC90</b> est le petit automate de la famille MTC (LMT, Lidköping), prévu pour les machines qui ont peu
d'entrées / sorties : machines à laver, convoyeurs, machines de contrôle, petites machines d'assemblage. Il se
<b>programme exactement comme un MTC86 / MTC88</b>, avec les mêmes outils (compilateurs de V30_root) : le programme
.MTC s'écrit et se lit de la même façon dans MTC Notepad.</p>
""" + _TABLE + r"""
<tr><th>Élément</th><th>MTC90</th></tr>
<tr><td>Alimentation</td><td>24 V continu (15 à 40 V), 50 W, fusible 2 A temporisé 5×20 accessible de l'extérieur</td></tr>
<tr><td>Entrées</td><td>24 entrées 24 V (3 groupes de 8), seuil vers 10 V ; <b>+24</b> avec une carte SIO</td></tr>
<tr><td>Sorties</td><td>24 sorties 24 V, 2 A chacune (3 groupes de 8) ; <b>+24</b> avec une carte SIO</td></tr>
<tr><td>Processeur</td><td>Intel 80188 à 8 MHz (le même cœur que le MTC86, bus externe 8 bits) ; pas de coprocesseur
8087 : les calculs en virgule flottante sont émulés (un peu plus lents)</td></tr>
<tr><td>Mémoire programme</td><td><b>FLASH 128 Ko</b> chargée <b>par le câble série</b> : pas d'EPROM à graver pour le
programme (voir <a href="#mtc90-memory">Mémoire et taille des programmes</a>)</td></tr>
<tr><td>Communication</td><td>2 ports RS232 (Sub-D 25 broches mâles, non isolés) : <b>A</b> = liaison hôte,
<b>B</b> = Monitor (chargement du programme)</td></tr>
<tr><td>Face avant</td><td>Afficheur LCD 2×40 caractères rétroéclairé, clavier 25 touches, voyants de toutes les
entrées / sorties et 5 voyants d'état (<a href="#mtc90-leds">Voyants d'état</a>)</td></tr>
<tr><td>Sécurité</td><td>Sortie <b>watchdog</b> (contact de relais) sur le connecteur d'alimentation</td></tr>
</table>
<h3>1) Ce qui change par rapport aux MTC80 / MTC86</h3>
<ul>
<li><b>Chargement</b> : le .HEX compilé est envoyé dans la mémoire FLASH par le port B (<b>Outils &gt; Injecter dans
le MTC90…</b>), au lieu d'être gravé dans deux EPROM.</li>
<li><b>Mémoire</b> : 128 Ko pour le programme MTC et les routines utilisateur ; un programme qui tourne sur un MTC86
peut être <b>trop gros</b> ou mal placé pour un MTC90.</li>
<li><b>Calculs</b> : virgule flottante émulée, et boucles longues plus risquées (watchdog).</li>
</ul>
""" + _NOTE.format(r"""Pages de ce chapitre : <a href="#mtc90-memory">Mémoire et taille des programmes</a> ·
<a href="#mtc90-load">Charger un programme</a> · <a href="#mtc90-leds">Voyants d'état</a> ·
<a href="#mtc90-trouble">Dépannage</a> · <a href="#mtc90-wiring">Raccordements</a>"""
                   ) + r"""
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>À retenir</b><br>
1) Même langage et mêmes compilateurs que le MTC86.<br>
2) Programme chargé en <b>FLASH</b> par le port B, sans EPROM à graver.<br>
3) 24 entrées et 24 sorties de base, extension SIO possible.</td></tr></table>
"""),

    ("mtc90-memory", "Mémoire et taille des programmes", r"""
<p>Le MTC90 utilise quatre sortes de mémoire. Adresses au format segment:offset du 80188.</p>
""" + _TABLE + r"""
<tr><th>Adresses</th><th>Contenu</th><th>Mémoire</th></tr>
<tr><td>C000:0H – FFFF:FH</td><td>Système : RMX, exécuteur MTC, programme de test</td><td>EPROM 256 Ko</td></tr>
<tr><td>A000:0H – BFFF:FH</td><td>Mémoire vidéo éventuelle des cartes PC</td><td>—</td></tr>
<tr><td>8000:0H – 9FFF:FH</td><td>Non utilisé</td><td>—</td></tr>
<tr><td><b>6000:0H – 7FFF:FH</b></td><td><b>Programme MTC et routines utilisateur</b></td><td><b>FLASH 128 Ko</b></td></tr>
<tr><td>4000:0H – 5FFF:FH</td><td>Optionnel</td><td>FLASH / VRAM 128 Ko</td></tr>
<tr><td>2000:0H – 3FFF:FH</td><td>Registres et drapeaux MTC (gardés hors tension), horloge</td><td>NVR 32 Ko</td></tr>
<tr><td>0000:0H – 1FFF:FH</td><td>Données (effacées à la coupure)</td><td>VRAM 128 Ko</td></tr>
</table>
<h3>1) Ce qu'il faut retenir</h3>
<ul>
<li>Le programme compilé doit <b>tenir dans 128 Ko</b> de FLASH. À la fin d'une injection, le MTC annonce le nombre
d'octets reçus (« 31997 bytes received ») : MTC Notepad l'affiche et le note dans le journal d'injection.</li>
<li>Les <b>registres et drapeaux</b> (R, L…) sont en NVR (32 Ko) : un programme qui en déclare beaucoup peut
dépasser la capacité NVR d'un MTC90 équipé différemment.</li>
<li>Le <b>logiciel système</b> (EPROM : RMX, exécuteur, moniteur) a plusieurs versions ; le moniteur affiche la sienne au
démarrage (« MTC System monitor Version 2.3a »). Deux MTC90 de versions différentes peuvent ne pas accepter le même
programme.</li>
</ul>
""" + _WARN.format(r"""<b>Vécu au service (novembre 2026)</b> : un programme qui fonctionne sur un MTC90 a laissé un autre MTC90
<b>écran vide avec défaut watchdog</b> après un chargement pourtant complet (« Download finished »), avec MTC Notepad
comme avec Tera Term. Cause probable : programme trop gros ou version système différente. Avant d'injecter un
programme venu d'une autre machine : noter la version du moniteur des deux automates et garder sous la main le .HEX
qui tournait avant, pour pouvoir revenir en arrière.""") + r"""
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>À retenir</b><br>
1) Programme MTC et routines : FLASH 128 Ko, de 6000:0H à 7FFF:FH.<br>
2) Registres et flags : NVR 32 Ko, conservés hors tension.<br>
3) Avant de charger le programme d'une autre machine : comparer les versions du moniteur et garder l'ancien .HEX.</td></tr></table>
"""),

    ("mtc90-load", "Charger un programme (port B)", r"""
<p>Le programme se charge par le <b>port B</b> (connecteur X9, repéré « Monitor »). Le port B est en
<b>9600 bauds, 8 bits, sans parité, 1 bit d'arrêt</b> en mode moniteur. Le port A (X8, « Host ») sert à la liaison
avec un poste hôte ; sa vitesse se règle dans le registre <b>R10</b> (300 à 19200 bauds).</p>
<h3>1) Avec MTC Notepad</h3>
<p><b>Outils &gt; Injecter dans le MTC90…</b> fait toute la procédure et affiche l'échange
(<a href="#compile-inject">Injecter dans un MTC90</a>).</p>
<h3>2) La procédure du manuel (pour comprendre ou dépanner à la main)</h3>
""" + _TABLE + r"""
<tr><th>Étape</th><th>Tapé sur le PC</th><th>Réponse du MTC</th></tr>
<tr><td>Se connecter</td><td>Entrée</td><td><code>mon&gt;</code> (ou <code>MON&gt;</code>)</td></tr>
<tr><td>Arrêter le MTC s'il tourne</td><td><code>ST</code> puis <code>Y</code></td><td><code>MTC STOPPED</code> ; s'il était
déjà arrêté, le moniteur redémarre : « Press any terminal key for monitor mode » → Entrée</td></tr>
<tr><td>Mode chargement</td><td><code>LO</code></td><td>« 1. NVR (default) / 2. FLASH MEMORY »</td></tr>
<tr><td>Mémoire FLASH</td><td><code>2</code></td><td>« Erase FLASH memory ? »</td></tr>
<tr><td>Effacement</td><td><code>Y</code> puis <code>Y</code></td><td>points, puis « FLASH memory erased », « Waiting… »</td></tr>
<tr><td>Envoi du .HEX</td><td>envoi du fichier</td><td>« Download started », tirets, « Download finished »,
« nnnnn bytes received »</td></tr>
<tr><td>Redémarrer</td><td>—</td><td><b>couper puis remettre l'alimentation</b> du MTC90</td></tr>
</table>
""" + _NOTE.format(r"""Le manuel d'origine utilisait MS-Kermit (<code>SET SPEED 9600</code>, <code>CON</code>,
<code>TR XXX.hex \0</code>) ; le service a ensuite utilisé Hyperterminal puis Tera Term (Fichier &gt; Envoyer un
fichier). MTC Notepad fait la même chose.""") + _WARN.format(r"""Le <b>chargement en FLASH ne fonctionne pas sous 16 V</b>
d'alimentation. Utiliser un câble série <b>torsadé</b> en bon état : des caractères illisibles dans le terminal
(« ÍoN? » au lieu de « mon> ») viennent du câble, du connecteur ou de l'adaptateur USB.""")),

    ("mtc90-leds", "Voyants d'état", r"""
<p>Cinq voyants à droite de l'afficheur indiquent l'état du système. De gauche à droite :
<b>Watchdog</b>, <b>Monitor</b>, <b>Error</b>, <b>Slave</b>, <b>Run</b>.
Légende : """ + _ON + " allumé · " + _OFF + " éteint · " + _BLINK + r""" clignotant.</p>
""" + _TABLE + r"""
<tr><th>Watchdog</th><th>Monitor</th><th>Error</th><th>Slave</th><th>Run</th><th>Signification</th></tr>
<tr>""" + _leds(_ON, _OFF, _OFF, _OFF, _ON) + r"""<td>Fonctionnement normal (watchdog déclaré dans le programme)</td></tr>
<tr>""" + _leds(_OFF, _BLINK, _OFF, _OFF, _ON) + r"""<td>MTC90 en mode moniteur (pas un défaut : programme arrêté,
chargement…)</td></tr>
<tr>""" + _leds(_BLINK, _OFF, _OFF, _OFF, _ON) + r"""<td><b>Le processeur exécute du code illégal après
déclenchement du watchdog</b> : programme planté (voir <a href="#mtc90-trouble">Dépannage</a>)</td></tr>
<tr>""" + _leds(_OFF, _ON, _ON, _ON, _OFF) + r"""<td>Le processeur est remis à zéro en permanence</td></tr>
<tr>""" + _leds(_OFF, _ON, _ON, _ON, _ON) + r"""<td>Le processeur tourne mais n'a pas initialisé le matériel</td></tr>
<tr>""" + _leds(_OFF, _OFF, _BLINK, _OFF, _ON) + r"""<td>Erreur de diagnostic matériel (prévu, pas encore utilisé
dans la version du manuel)</td></tr>
</table>
<p>Si un message d'erreur s'affiche sur l'écran LCD, il se lit comme sur les autres MTC (manuel système MTC86).</p>
"""),

    ("mtc90-trouble", "Dépannage", r"""
""" + _TABLE + r"""
<tr><th>Symptôme</th><th>À vérifier</th></tr>
<tr><td><b>Ne démarre pas</b>, LCD non éclairé</td><td>Tension entre broches 1 et 2 du connecteur d'alimentation
(X4) ; inversion de polarité ; fusible et porte-fusible ; tensions aux points de test P11 de la carte (le −12 V n'est
pas raccordé)</td></tr>
<tr><td><b>LCD éclairé mais sans texte</b></td><td>Tensions à P11 (+5 V à ±5 %) ; voyant Run seul allumé ; EPROM
en IC7 bien enfoncée ; NVR en IC6 bien enfoncée (plus petite que le support, calée à droite côté inductance) ; nappe
de l'afficheur</td></tr>
<tr><td><b>Défaut watchdog</b></td><td><b>Boucles dans le programme MTC</b> ; cadence de traitement trop élevée
(le watchdog finit par déclencher) ; trop de boucles dans une routine utilisateur. Juste après un chargement :
programme non adapté à cet automate (taille, version système) → recharger le programme qui tournait avant
(<a href="#mtc90-memory">Mémoire</a>)</td></tr>
<tr><td><b>Liaison série</b> muette ou caractères illisibles</td><td>Port B : 9600, 8 bits, sans parité, 1 bit d'arrêt
(port A : vitesse de R10) ; câble torsadé ; mesurer RXD, TXD, RTS, CTS (−10 V au repos, ±10 V pendant
l'émission ; RXD et CTS au-dessus de +10 V pendant l'émission) ; −10 V à P11. Une décharge électrostatique ou un écart
de masse peut détruire les circuits des ports A et B.</td></tr>
<tr><td><b>Clavier</b> qui ne répond pas</td><td>Avec un programme à transitions très fréquentes, le clavier a une
priorité très basse et paraît ne pas répondre ; sinon nappe du clavier vers la carte. Une touche qui fait autre
chose : un ou deux fils de la nappe coupés.</td></tr>
<tr><td><b>Entrée</b> non vue</td><td>Masse du groupe de 8 raccordée (broche 10) ; tension supérieure à 10 V ;
entrée <b>déclarée</b> dans le programme ; impulsion plus longue qu'environ 30 ms</td></tr>
<tr><td><b>Sortie</b> qui ne s'active pas</td><td>Alimentation +24 V et masse du groupe ; courant ≤ 2 A ;
surchauffe (température élevée, beaucoup de sorties chargées) ; sortie <b>déclarée</b> dans le programme</td></tr>
<tr><td>Sortie à plus de 3 V alors qu'elle est éteinte</td><td>Normal si la charge dépasse 10 kΩ (petit courant de
surveillance du circuit de sortie)</td></tr>
<tr><td>Afficheur illisible ou inversé</td><td>Au-delà de 50 °C le LCD peut mal fonctionner (le MTC90 lui-même tient
jusqu'à 55 °C) ; ventilateur en option</td></tr>
</table>
"""),

    ("mtc90-wiring", "Raccordements", r"""
""" + _TABLE + r"""
<tr><th>Connecteur</th><th>Rôle</th><th>Broches</th></tr>
<tr><td>X4 (4 points)</td><td>Alimentation et watchdog</td><td>1 : +24 V · 2 : 0 V (masse commune de la logique,
reliée au boîtier) · 3 et 4 : contact du relais watchdog</td></tr>
<tr><td>X1, X2, X3 (10 points)</td><td>Entrées 1–8, 9–16, 17–24</td><td>1 : non utilisée · 2 à 9 : entrées ·
10 : masse du groupe</td></tr>
<tr><td>X5, X6, X7 (10 points)</td><td>Sorties 1–8, 9–16, 17–24</td><td>1 : +24 V du groupe · 2 à 9 : sorties ·
10 : masse du groupe</td></tr>
<tr><td>X8 (Sub-D 25)</td><td>Port A, liaison hôte</td><td rowspan="2">1 : blindage · 2 : TXD · 3 : RXD · 4 : RTS ·
5 : CTS · 7 : masse signal</td></tr>
<tr><td>X9 (Sub-D 25)</td><td>Port B, Monitor (chargement)</td></tr>
<tr><td>X10</td><td>Port esclave</td><td>—</td></tr>
</table>
<h3>1) Points importants</h3>
<ul>
<li><b>Alimentation en étoile</b> : relier +24 V et 0 V du MTC90 et des charges en un seul point. Si possible, une
alimentation pour le MTC90 et une autre pour les entrées / sorties. Avec une alimentation non régulée, vérifier
l'ondulation à pleine charge.</li>
<li><b>Au moins 16 V</b> : en dessous, le relais watchdog n'est plus garanti et le chargement en FLASH ne fonctionne
pas. Protection contre l'inversion et au-delà d'environ 40 V : le fusible fond.</li>
<li><b>Entrées</b> : isolées par optocoupleurs, par groupe de 8 ; actif entre 15 et 40 V, inactif sous 8 V ;
30 mA au plus ; une entrée en l'air est vue à 0.</li>
<li><b>Sorties</b> : 10 à 40 V par groupe ; 2 A par sortie (limitation à 5 A, protection thermique) ; diodes de roue
libre internes ; <b>pas de fusible interne</b> sur l'alimentation des sorties : fusibles extérieurs.</li>
<li><b>Watchdog</b> : contact sans polarité, limité à 1,5 A par une résistance CTP (après déclenchement, couper et
laisser refroidir) ; <b>pas de diode interne</b> : en commander un relais ou une charge inductive demande une diode
de roue libre sur la charge.</li>
<li><b>Montage</b> : rail DIN 35 mm ou découpe de panneau 350 × 122 mm ; laisser 100 mm libres autour (sauf devant et
dessous) pour l'aération ; 20 à 55 °C ; ventilateur 80 × 80 mm 24 V en option.</li>
<li><b>Carte SIO</b> : dans un emplacement PC du MTC90, ajoute jusqu'à 24 entrées et 24 sorties (24 E/S par
carte au plus), câblées comme celles de base.</li>
</ul>
"""),
]

MTC90_EN = [
    ("mtc90", "The MTC90 at a glance", r"""
<p>The <b>MTC90</b> is the small controller of the MTC family (LMT, Lidköping), meant for machines with few inputs /
outputs: washing machines, conveyors, inspection machines, small assembly machines. It is <b>programmed exactly like
an MTC86 / MTC88</b>, with the same tools (V30_root compilers): the .MTC program is written and read the same way in
MTC Notepad.</p>
""" + _TABLE + r"""
<tr><th>Item</th><th>MTC90</th></tr>
<tr><td>Power</td><td>24 V DC (15 to 40 V), 50 W, 2 A slow fuse 5×20 reachable from outside</td></tr>
<tr><td>Inputs</td><td>24 inputs 24 V (3 groups of 8), threshold about 10 V; <b>+24</b> with an SIO board</td></tr>
<tr><td>Outputs</td><td>24 outputs 24 V, 2 A each (3 groups of 8); <b>+24</b> with an SIO board</td></tr>
<tr><td>Processor</td><td>Intel 80188 at 8 MHz (same core as the MTC86, 8-bit external bus); no 8087 coprocessor:
floating-point is emulated (a little slower)</td></tr>
<tr><td>Program memory</td><td><b>128 KB FLASH</b> loaded <b>through the serial cable</b>: no EPROM to burn for the
program (see <a href="#mtc90-memory">Memory and program size</a>)</td></tr>
<tr><td>Communication</td><td>2 RS232 ports (25-pin male D-sub, not isolated): <b>A</b> = host link,
<b>B</b> = Monitor (program loading)</td></tr>
<tr><td>Front panel</td><td>Backlit 2×40 LCD, 25-key keyboard, LEDs for every input / output and 5 status LEDs
(<a href="#mtc90-leds">Status LEDs</a>)</td></tr>
<tr><td>Safety</td><td><b>Watchdog</b> output (relay contact) on the power connector</td></tr>
</table>
<h3>1) What differs from the MTC80 / MTC86</h3>
<ul>
<li><b>Loading</b>: the compiled .HEX is sent to FLASH memory through port B (<b>Tools &gt; Load into the
MTC90…</b>) instead of being burnt into two EPROMs.</li>
<li><b>Memory</b>: 128 KB for the MTC program and user routines; a program that runs on an MTC86 may be <b>too
large</b> or wrongly placed for an MTC90.</li>
<li><b>Calculations</b>: emulated floating-point, and long loops are riskier (watchdog).</li>
</ul>
""" + _NOTE.format(r"""Pages of this chapter: <a href="#mtc90-memory">Memory and program size</a> ·
<a href="#mtc90-load">Loading a program</a> · <a href="#mtc90-leds">Status LEDs</a> ·
<a href="#mtc90-trouble">Troubleshooting</a> · <a href="#mtc90-wiring">Connections</a>""") + r"""
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Remember</b><br>
1) Same language and compilers as the MTC86.<br>
2) Program loaded into <b>FLASH</b> through port B, no EPROM to burn.<br>
3) 24 inputs and 24 outputs as standard, SIO extension possible.</td></tr></table>
"""),

    ("mtc90-memory", "Memory and program size", r"""
<p>The MTC90 uses four kinds of memory. Addresses in 80188 segment:offset form.</p>
""" + _TABLE + r"""
<tr><th>Addresses</th><th>Contents</th><th>Memory</th></tr>
<tr><td>C000:0H – FFFF:FH</td><td>System: RMX, MTC executor, test program</td><td>256 KB EPROM</td></tr>
<tr><td>A000:0H – BFFF:FH</td><td>Optional video memory of PC boards</td><td>—</td></tr>
<tr><td>8000:0H – 9FFF:FH</td><td>Not used</td><td>—</td></tr>
<tr><td><b>6000:0H – 7FFF:FH</b></td><td><b>MTC program and user routines</b></td><td><b>128 KB FLASH</b></td></tr>
<tr><td>4000:0H – 5FFF:FH</td><td>Optional</td><td>128 KB FLASH / VRAM</td></tr>
<tr><td>2000:0H – 3FFF:FH</td><td>MTC registers and flags (kept without power), clock</td><td>32 KB NVR</td></tr>
<tr><td>0000:0H – 1FFF:FH</td><td>Data (lost at power-off)</td><td>128 KB VRAM</td></tr>
</table>
<h3>1) Key points</h3>
<ul>
<li>The compiled program must <b>fit in 128 KB</b> of FLASH. At the end of a load the MTC reports the bytes received
(“31997 bytes received”): MTC Notepad shows it and writes it to the load log.</li>
<li><b>Registers and flags</b> (R, L…) live in NVR (32 KB): a program declaring many of them may exceed the
NVR capacity of a differently equipped MTC90.</li>
<li>The <b>system software</b> (EPROM: RMX, executor, monitor) exists in several versions; the monitor shows its own at
start-up (“MTC System monitor Version 2.3a”). Two MTC90s with different versions may not accept the same program.</li>
</ul>
""" + _WARN.format(r"""<b>Field experience (November 2026)</b>: a program that runs on one MTC90 left another MTC90 with a
<b>blank screen and a watchdog fault</b> after a complete load (“Download finished”), with MTC Notepad as with Tera Term.
Likely cause: program too large or different system version. Before loading a program taken from another machine:
note the monitor version of both controllers and keep the .HEX that ran before, so you can go back.""") + r"""
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Remember</b><br>
1) MTC program and routines: 128 KB FLASH, from 6000:0H to 7FFF:FH.<br>
2) Registers and flags: 32 KB NVR, kept at power-off.<br>
3) Before loading another machine's program: compare monitor versions and keep the old .HEX.</td></tr></table>
"""),

    ("mtc90-load", "Loading a program (port B)", r"""
<p>The program is loaded through <b>port B</b> (connector X9, marked “Monitor”). Port B runs at <b>9600 baud, 8 bits,
no parity, 1 stop bit</b> in monitor mode. Port A (X8, “Host”) is the host link; its speed is set in register
<b>R10</b> (300 to 19200 baud).</p>
<h3>1) With MTC Notepad</h3>
<p><b>Tools &gt; Load into the MTC90…</b> runs the whole procedure and shows the exchange
(<a href="#compile-inject">Loading into an MTC90</a>).</p>
<h3>2) The manual's procedure (to understand or troubleshoot by hand)</h3>
""" + _TABLE + r"""
<tr><th>Step</th><th>Typed on the PC</th><th>MTC answer</th></tr>
<tr><td>Connect</td><td>Enter</td><td><code>mon&gt;</code> (or <code>MON&gt;</code>)</td></tr>
<tr><td>Stop the MTC if running</td><td><code>ST</code> then <code>Y</code></td><td><code>MTC STOPPED</code>; if already
stopped, the monitor restarts: “Press any terminal key for monitor mode” → Enter</td></tr>
<tr><td>Load mode</td><td><code>LO</code></td><td>“1. NVR (default) / 2. FLASH MEMORY”</td></tr>
<tr><td>FLASH memory</td><td><code>2</code></td><td>“Erase FLASH memory ?”</td></tr>
<tr><td>Erase</td><td><code>Y</code> then <code>Y</code></td><td>dots, then “FLASH memory erased”, “Waiting…”</td></tr>
<tr><td>Send the .HEX</td><td>file transfer</td><td>“Download started”, dashes, “Download finished”,
“nnnnn bytes received”</td></tr>
<tr><td>Restart</td><td>—</td><td><b>switch the MTC90 power off and on</b></td></tr>
</table>
""" + _NOTE.format(r"""The original manual used MS-Kermit (<code>SET SPEED 9600</code>, <code>CON</code>,
<code>TR XXX.hex \0</code>); the department later used Hyperterminal then Tera Term (File &gt; Send file). MTC Notepad
does the same.""") + _WARN.format(r"""<b>FLASH loading does not work below 16 V</b> supply. Use a <b>twisted</b> serial
cable in good condition: unreadable characters in the terminal (“ÍoN?” instead of “mon>”) come from the cable,
connector or USB adapter.""")),

    ("mtc90-leds", "Status LEDs", r"""
<p>Five LEDs to the right of the display show the system state. From left to right: <b>Watchdog</b>, <b>Monitor</b>,
<b>Error</b>, <b>Slave</b>, <b>Run</b>. Key: """ + _ON + " on · " + _OFF + " off · " + _BLINK + r""" flashing.</p>
""" + _TABLE + r"""
<tr><th>Watchdog</th><th>Monitor</th><th>Error</th><th>Slave</th><th>Run</th><th>Meaning</th></tr>
<tr>""" + _leds(_ON, _OFF, _OFF, _OFF, _ON) + r"""<td>Normal operation (watchdog declared in the program)</td></tr>
<tr>""" + _leds(_OFF, _BLINK, _OFF, _OFF, _ON) + r"""<td>MTC90 in monitor mode (not a fault: program stopped,
loading…)</td></tr>
<tr>""" + _leds(_BLINK, _OFF, _OFF, _OFF, _ON) + r"""<td><b>CPU executing illegal code after a watchdog trip</b>:
crashed program (see <a href="#mtc90-trouble">Troubleshooting</a>)</td></tr>
<tr>""" + _leds(_OFF, _ON, _ON, _ON, _OFF) + r"""<td>CPU continuously reset</td></tr>
<tr>""" + _leds(_OFF, _ON, _ON, _ON, _ON) + r"""<td>CPU running but hardware not initialised</td></tr>
<tr>""" + _leds(_OFF, _OFF, _BLINK, _OFF, _ON) + r"""<td>Hardware diagnostic error (planned, not yet used in the
manual's version)</td></tr>
</table>
<p>Error messages on the LCD read as on the other MTCs (MTC86 system manual).</p>
"""),

    ("mtc90-trouble", "Troubleshooting", r"""
""" + _TABLE + r"""
<tr><th>Symptom</th><th>Check</th></tr>
<tr><td><b>Does not start</b>, LCD not lit</td><td>Voltage between pins 1 and 2 of the power connector (X4); reversed
polarity; fuse and holder; voltages at test points P11 on the board (−12 V is not connected)</td></tr>
<tr><td><b>LCD lit but no text</b></td><td>Voltages at P11 (+5 V within ±5 %); only the Run LED on; EPROM in IC7
fully seated; NVR in IC6 fully seated (smaller than the socket, pushed to the right towards the inductor); display
cable</td></tr>
<tr><td><b>Watchdog fault</b></td><td><b>Loops in the MTC program</b>; too high process rate (the watchdog trips
after a while); too many loops in a user routine. Right after a load: program not suited to this controller (size,
system version) → reload the program that ran before (<a href="#mtc90-memory">Memory</a>)</td></tr>
<tr><td><b>Serial link</b> silent or unreadable characters</td><td>Port B: 9600, 8 bits, no parity, 1 stop bit (port A:
speed from R10); twisted cable; measure RXD, TXD, RTS, CTS (−10 V at rest, ±10 V while sending; RXD and CTS above
+10 V while sending); −10 V at P11. Electrostatic discharge or ground offsets can destroy the port A and B
drivers.</td></tr>
<tr><td><b>Keyboard</b> not responding</td><td>With a program with very frequent transitions the keyboard has very low
priority and seems dead; otherwise keyboard cable to the board. A key doing something else: one or two wires of the
cable broken.</td></tr>
<tr><td><b>Input</b> not seen</td><td>Ground of the group of 8 connected (pin 10); voltage above 10 V; input
<b>declared</b> in the program; pulse longer than about 30 ms</td></tr>
<tr><td><b>Output</b> not switching on</td><td>+24 V supply and ground of the group; current ≤ 2 A; overheating (high
temperature, many loaded outputs); output <b>declared</b> in the program</td></tr>
<tr><td>Output above 3 V while off</td><td>Normal with a load above 10 kΩ (small supervision current of the output
circuit)</td></tr>
<tr><td>Display unreadable or inverted</td><td>Above 50 °C the LCD may misbehave (the MTC90 itself works up to
55 °C); optional fan</td></tr>
</table>
"""),

    ("mtc90-wiring", "Connections", r"""
""" + _TABLE + r"""
<tr><th>Connector</th><th>Use</th><th>Pins</th></tr>
<tr><td>X4 (4 points)</td><td>Power and watchdog</td><td>1: +24 V · 2: 0 V (logic common ground, tied to the case) ·
3 and 4: watchdog relay contact</td></tr>
<tr><td>X1, X2, X3 (10 points)</td><td>Inputs 1–8, 9–16, 17–24</td><td>1: not used · 2 to 9: inputs · 10: group
ground</td></tr>
<tr><td>X5, X6, X7 (10 points)</td><td>Outputs 1–8, 9–16, 17–24</td><td>1: group +24 V · 2 to 9: outputs · 10: group
ground</td></tr>
<tr><td>X8 (D-sub 25)</td><td>Port A, host link</td><td rowspan="2">1: shield · 2: TXD · 3: RXD · 4: RTS · 5: CTS ·
7: signal ground</td></tr>
<tr><td>X9 (D-sub 25)</td><td>Port B, Monitor (loading)</td></tr>
<tr><td>X10</td><td>Slave port</td><td>—</td></tr>
</table>
<h3>1) Key points</h3>
<ul>
<li><b>Star power wiring</b>: tie the +24 V and 0 V of the MTC90 and of the loads at one point. If possible, one
supply for the MTC90 and another for the I/O. With an unregulated supply, check the ripple at full load.</li>
<li><b>At least 16 V</b>: below that the watchdog relay is no longer guaranteed and FLASH loading does not work.
Protection against reversed polarity and above about 40 V: the fuse blows.</li>
<li><b>Inputs</b>: optocoupled, per group of 8; on between 15 and 40 V, off below 8 V; 30 mA max; an open input reads
as 0.</li>
<li><b>Outputs</b>: 10 to 40 V per group; 2 A per output (limited at 5 A, thermal protection); internal flyback
diodes; <b>no internal fuse</b> on the output supply: external fuses.</li>
<li><b>Watchdog</b>: non-polarised contact, limited to 1.5 A by a PTC resistor (after a trip, switch off and let it
cool); <b>no internal diode</b>: driving a relay or inductive load needs a flyback diode across the load.</li>
<li><b>Mounting</b>: 35 mm DIN rail or 350 × 122 mm panel cut-out; leave 100 mm free around (except front and
bottom) for airflow; 20 to 55 °C; optional 80 × 80 mm 24 V fan.</li>
<li><b>SIO board</b>: in a PC slot of the MTC90, adds up to 24 inputs and 24 outputs (24 I/O per
board at most), wired like the base ones.</li>
</ul>
"""),
]
