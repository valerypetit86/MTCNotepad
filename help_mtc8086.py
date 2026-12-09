"""
Aide « Automates MTC80 / MTC86 » (1.13.0) : ce qu'il faut savoir sur la famille MTC, d'après
« How to write PL/MTC programs » (SKF / LMT) et le support « Formation MTC » de l'usine de Saint-Cyr (Méthodes
Automatismes, 1991). Groupe de pages du sommaire de l'aide, ouvert aussi par Aide > Automates MTC80 / MTC86.
Les pages « Comprendre le MTC » (help_texts.py) détaillent déjà le langage : ici, la famille, les différences 8 / 16
bits, le matériel, les outils et la méthode.
"""

_NOTE = '<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td>{}</td></tr></table>'
_WARN = '<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#FFF4CE"><tr><td>{}</td></tr></table>'
_TABLE = '<table border="1" cellspacing="0" cellpadding="4" width="100%">'

_TOC_FR = _NOTE.format(
    """Pages de ce chapitre : <a href="#mtc8086">La famille MTC</a> · <a href="#mtc8086-diff">MTC80 et MTC86 :
différences</a> · <a href="#mtc8086-hw">Matériel et cartes</a> · <a href="#mtc8086-mem">Mémoire et EPROM du MTC86</a>
· <a href="#mtc8086-nm">Moteurs numériques (cartes NM)</a> · <a href="#mtc8086-tools">Outils et compilation</a> ·
<a href="#mtc8086-safety">Sécurité et modes de marche</a> · <a href="#mtc8086-method">Méthode et conventions</a>""")
_TOC_EN = _NOTE.format(
    """Pages of this chapter: <a href="#mtc8086">The MTC family</a> · <a href="#mtc8086-diff">MTC80 and MTC86:
differences</a> · <a href="#mtc8086-hw">Hardware and boards</a> · <a href="#mtc8086-mem">MTC86 memory and EPROMs</a> ·
<a href="#mtc8086-nm">Numeric motors (NM boards)</a> · <a href="#mtc8086-tools">Tools and compilation</a> ·
<a href="#mtc8086-safety">Safety and operating modes</a> · <a href="#mtc8086-method">Method and conventions</a>""")

MTC8086_FR = [
    ("mtc8086", "La famille MTC", r"""
<p>Au début des années 1980, le groupe SKF définit un cahier des charges d'automate qu'aucun produit du marché ne
remplit : il développe le <b>MTC</b> (<i>Machine Tool Control</i>), avec son langage <b>PL/MTC</b>, son compilateur et
son exécuteur. Le système s'appuie sur le bus et les logiciels Intel (Multibus, RMX) et sur des cartes d'interface
propres à SKF / LMT.</p>
""" + _TABLE + r"""
<tr><th>Modèle</th><th>Processeur, bus</th><th>Capacité</th><th>Remarques</th></tr>
<tr><td><b>MTC80</b></td><td>8085 (8 bits), Multibus I, RMX I</td><td>—</td><td>L'original ; obsolète, remplacé par
le MTC86 ou le MTC88</td></tr>
<tr><td>MTC-MICRO</td><td>8085 (8 bits), bus « Matrix »</td><td>—</td><td>Version économique, très peu développée ;
obsolète</td></tr>
<tr><td><b>MTC86</b></td><td>80186 à 8 MHz (16 bits), Multibus I, RMX86</td><td>jusqu'à 256 entrées (24 V ou NAMUR),
256 sorties 24 V (0,4 à 2 A selon la carte), moteurs pas à pas et courant continu, entrées / sorties analogiques</td>
<td>Depuis 1988</td></tr>
<tr><td><b>MTC88</b></td><td>8088 (16 bits), bus PC</td><td>112 entrées, 56 sorties</td><td>Depuis 1990</td></tr>
<tr><td><b>MTC90</b></td><td>80188, compact</td><td>24 entrées, 24 sorties</td><td>Petites applications, 1992 :
voir le chapitre <a href="#mtc90">Automate MTC90</a></td></tr>
</table>
<p><b>Exemples d'applications</b> : MTC86 — rectifieuses, tours, machines d'appariement ; MTC88 — machines de
mesure, rodeuses, machines d'assemblage ; MTC90 — machines à laver, convoyeurs Flex-link, machines de contrôle.</p>
<h3>1) Ce qui ne change pas d'un modèle à l'autre</h3>
<ul>
<li>Les programmes sont <b>compatibles à près de 100 %</b> : un programme écrit pour un MTC80 tourne sur un MTC86 ou un
MTC88 sans modification, ou presque. Les modèles 16 bits ajoutent des possibilités au langage
(<a href="#mtc8086-diff">différences</a>).</li>
<li>Le <b>compilateur MTC</b> (en une seule passe : d'où les déclarations en tête) transforme le programme en tables ;
l'<b>exécuteur MTC</b>, une sorte d'interpréteur, travaille sur ces tables. Tables et exécuteur sont en EPROM
(en mémoire FLASH sur le MTC90).</li>
<li>Le fonctionnement est <b>événementiel</b> : une condition n'est évaluée que lorsqu'une de ses variables change
(<a href="#mtc-principe">principe de fonctionnement</a>).</li>
<li>Le programme MTC a <b>deux rôles d'égale importance</b> : décrire le cycle de la machine au compilateur, et
servir de <b>documentation de maintenance</b>. D'où l'importance des commentaires.</li>
</ul>
""" + _TOC_FR + r"""
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>À retenir</b><br>
1) Un programme MTC80 tourne sur MTC86 / MTC88 presque sans modification ; l'inverse demande des vérifications.<br>
2) Le compilateur produit des <b>tables</b> ; l'exécuteur MTC les exploite, en fonctionnement <b>événementiel</b>.<br>
3) Le programme est aussi la <b>documentation de maintenance</b> de la machine.</td></tr></table>
"""),

    ("mtc8086-diff", "MTC80 (8 bits) et MTC86 (16 bits) : différences", r"""
<h3>1) Limites du système</h3>
""" + _TABLE + r"""
<tr><th>Élément</th><th>MTC80</th><th>MTC86</th></tr>
<tr><td>Variables déclarées</td><td>750</td><td>1500</td></tr>
<tr><td>Références de variables dans les conditions</td><td>2800</td><td>6000</td></tr>
<tr><td>Séquences / étapes par séquence</td><td>30 / 100</td><td>100 / 100</td></tr>
<tr><td>Étapes au total</td><td>800 (500 selon le manuel)</td><td>1500</td></tr>
<tr><td>Références d'étapes</td><td>350</td><td>1500</td></tr>
<tr><td>Sélecteurs SA</td><td>100</td><td>100</td></tr>
<tr><td>Registres R</td><td>256</td><td>512</td></tr>
<tr><td>Flags d'événement E</td><td>256</td><td>512</td></tr>
<tr><td>Flags L (y compris LR, LT, LP, LV, SA, EN)</td><td>256</td><td>768</td></tr>
<tr><td>Variables numériques D (hors registres)</td><td>256</td><td>256</td></tr>
<tr><td>Entrées / sorties logiques ou matricielles</td><td>256 / 256</td><td>256 / 256</td></tr>
<tr><td>Termes dans une condition</td><td>30</td><td>30</td></tr>
<tr><td>Cartes d'interface</td><td>20</td><td>20</td></tr>
<tr><td>Plage numérique</td><td>± 999999</td><td>± 999999,999</td></tr>
<tr><td>Code / textes de l'application</td><td>64 Ko</td><td>64 Ko de textes au plus</td></tr>
</table>
<p>Ces chiffres sont ceux des documents de l'époque ; les dernières versions de l'exécuteur MTC86 vont plus loin sur
certains points (par exemple 1000 registres, 256 temporisations : voir <a href="#mtc-temps">temporisations</a>).</p>
<h3>2) Ce que le MTC80 n'accepte pas</h3>
""" + _TABLE + r"""
<tr><th>Écriture</th><th>MTC80</th><th>MTC86 / MTC88</th></tr>
<tr><td>Étape niée <code>\1T5</code> dans une condition</td><td>non</td><td>oui</td></tr>
<tr><td><code>\</code> devant une parenthèse : <code>\(SQ1 # SQ2)</code></td><td>non</td><td>oui</td></tr>
<tr><td>Comparaison dans une condition : <code>SQ1 &amp; (R100&gt;1000)</code></td><td>non</td><td>oui (passive)</td></tr>
<tr><td>Calculs</td><td><code>+</code> et <code>-</code> seulement, sur 6 chiffres ; un résultat négatif met
<b>L9</b> à 1 (à remettre à 0 par le programme avant le calcul)</td><td><code>+ - * /</code>, ± 999999,999 ; pas
de parenthèses ni de constante négative après un opérateur ; débordement → −2147483,648 et E004</td></tr>
<tr><td>Nom littéral d'un flag : <code>L100/AUTO</code></td><td>non</td><td>oui (2 à 6 caractères)</td></tr>
<tr><td>Appel de routine</td><td><code>CALLI(REGMUL)</code> : paramètres fixes, dans des registres convenus
(<code>R40=R100</code>, <code>R41=R101</code>, puis l'appel ; résultat dans R40)</td><td><code>CALLI_DEMO(R100,R101,5;R400,L150)</code>
: entrées ; sorties</td></tr>
<tr><td>Base de temps des temporisations</td><td>1/100 s : <code>DT100=100</code> = 1 s</td><td>1 s :
<code>DT100=1.000</code> = 1 s</td></tr>
<tr><td>Temporisations logicielles (sans carte)</td><td>64, décomptées de 2 toutes les 20 ms</td><td>200 (puis 256),
pas réel de 10 ms</td></tr>
<tr><td>Texte affiché (entre apostrophes dans le commentaire de déclaration)</td><td>pour E, SA et R seulement</td>
<td>pour toutes les variables (63 caractères au plus)</td></tr>
<tr><td>Interruptions pendant une évaluation</td><td>ignorées, mises en attente sur les cartes</td><td>mises en file
par l'exécuteur, traitées dans l'ordre</td></tr>
<tr><td>Aide au diagnostic (trace des changements de L, E et des étapes)</td><td>non</td><td>oui</td></tr>
</table>
""" + _WARN.format(r"""Passer un programme d'un MTC86 vers un MTC80 demande donc de vérifier ces écritures ; dans l'autre sens
(80 → 86), seule la <b>base de temps des temporisations</b> change : <code>DT1=200</code> faisait 2 s sur MTC80, il
ferait 200 s sur MTC86.""") + r"""
<h3>3) Réservé au système</h3>
<ul>
<li>Flags <b>L0 à L99</b>, flags d'événement <b>E0 à E99</b>, registres <b>R0 à R99</b> : réservés ou normalisés.</li>
<li>Registres non modifiables pendant le fonctionnement : <b>R248 à R255</b> (8 bits), <b>R480 à R511</b> (16 bits).</li>
<li>Gardés hors tension : flags L, registres R, sélecteurs SA. Remis à 0 à la mise sous tension : séquences (toutes à
l'étape 0) et flags E.</li>
<li>Noms : <b>6 caractères au plus</b> ; le deux-points n'est permis que si le nom commence par S (<code>SA1:2</code>).</li>
</ul>
""" + r"""
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>À retenir</b><br>
1) Le MTC80 calcule en <b>entiers</b>, avec + et - seulement, sans comparaison dans une condition.<br>
2) Base de temps : 1/100 s sur MTC80, 1 s sur MTC86 (<code>DT1=200</code> = 2 s sur MTC80, 200 s sur MTC86).<br>
3) Flags L, registres et SA sont conservés hors tension ; séquences et flags E sont remis à 0.</td></tr></table>
"""),

    ("mtc8086-hw", "Matériel et cartes", r"""
<h3>1) Cartes processeur</h3>
""" + _TABLE + r"""
<tr><th>Modèle</th><th>Carte</th><th>Caractéristiques</th></tr>
<tr><td>MTC80</td><td>SBC 80/24 (Intel)</td><td>8085 à 2,4 ou 4,8 MHz, 2 connecteurs SBX, jusqu'à 32 Ko de PROM, liaison
RS232, carte NVR1:1 pour la RAM non volatile</td></tr>
<tr><td>MTC80</td><td>CMC02 (Efisystème)</td><td>même processeur, EPROM 2716 à 27128 (4 à 60 Ko), 2 liaisons série</td></tr>
<tr><td>MTC80</td><td>CP1:1, CP1:2 (LMT)</td><td>copie de la 80/24 avec les fonctions MIO1:1 (bus Matrix) et NVR1:1</td></tr>
<tr><td>MTC86</td><td>iSBC 186/03A (Intel)</td><td>80186 à 8 MHz, coprocesseur 8087-1, 2 liaisons série (imprimante pour
la copie d'écran, communication), option SBX351 / SBX354 pour 2 liaisons de plus, SBX350 pour le clavier, SBC341 pour
32 Ko de RAM en plus</td></tr>
<tr><td>MTC86</td><td>CMC26 (Efisystème)</td><td>80186 aussi, mémoire nettement plus grande (EPROM jusqu'à 1 Mo)</td></tr>
</table>
<h3>2) Cartes d'interface</h3>
""" + _TABLE + r"""
<tr><th>Fonction</th><th>Cartes</th><th>À savoir</th></tr>
<tr><td>Entrées logiques (BI)</td><td>BI1:1 (LMT), Atelec, Efisystème : 32 entrées</td><td>Capteurs « switch »
24 V ou NAMUR ; la carte a 3 zones (index 0–7, 8–15, 16–31) réglées chacune par cavalier en switch ou en NAMUR ; la
carte détecte tout changement et interrompt le processeur. BID1:1 : module d'affichage des entrées.</td></tr>
<tr><td>Sorties logiques (BO)</td><td>BO1:1, BO2:1, BO3 ; carte S2SE sur MTC86 (32 sorties jusqu'à 400 mA)</td>
<td>24 V ; BO3 : 32 sorties 2 A, protégées contre la surchauffe et le court-circuit, avec message d'erreur
automatique sur MTC86. Les sorties sont <b>mémorisées</b> (verrouillées) par la carte. BOD1:1 : module
d'affichage.</td></tr>
<tr><td>Clavier / afficheur</td><td>KD1:1 (non isolée), KD2:1 (opto-isolée) ; afficheurs KDD1 (40 caractères),
KDD2 / KDD3 (2 × 40) ; claviers KDK1:1, MKK ; vidéo Matrox 25 × 80</td><td>La carte KD porte aussi les <b>6
temporisations matérielles</b> (pas réglé par cavalier : 1, 10, 100 ms ou 1 s ; 2 compteurs à entrée isolée pour
compter des événements) et le <b>watchdog</b>. Déclarations : <code>KD1 26/KD/00</code>, <code>WD1 28/WD/01</code>,
<code>DT1/LT1 16/TM/00</code>.</td></tr>
<tr><td>Moteurs numériques (NM)</td><td>NM1 (obsolète), NM2 (MTC80), NM3 (MTC86) ; amplis NMP1 (pas à pas),
NMP2 (courant continu) ; afficheur NMD1 ; isolation NMO1</td><td>1 ou 2 moteurs par carte :
<a href="#mtc8086-nm">Moteurs numériques</a></td></tr>
<tr><td>Analogique</td><td>Burr-Brown 8418B (32 entrées 12 bits), 8418A0 (idem + sorties), 8316 (sorties 12 bits)</td><td>—</td></tr>
<tr><td>Boutons et voyants</td><td>bus Matrix (MIO1 sur la carte processeur, modules MPB1 de 8 boutons)</td><td>Variables
<code>xx/MI/yy</code> et <code>xx/MO/yy</code></td></tr>
</table>
<h3>3) Adresses dans les déclarations</h3>
<p><code>SQ1 ⇥ 32/BI/00 ⇥ commentaire</code> : carte d'adresse <b>32</b> (réglée par cavaliers sur le connecteur de
la carte), type <b>BI</b>, index <b>00</b> (broche du connecteur, 0 à 31). Les cartes d'entrées commencent à l'adresse
32, les cartes de sorties à 128 (exemples courants en 16 bits : <code>131/BO/…</code>, <code>136/BO/…</code>). Deux cartes
du même type ont des adresses différentes. Sur MTC86, <b>toutes les entrées et sorties d'une carte doivent être
déclarées</b>, même inutilisées (sous un nom de réserve).</p>
"""),

    ("mtc8086-mem", "Mémoire et EPROM du MTC86", r"""
<h3>1) Sur la carte iSBC 186/03A</h3>
""" + _TABLE + r"""
<tr><th>Mémoire</th><th>Taille</th><th>Contenu</th></tr>
<tr><td>EPROM exécuteur</td><td>2 × 64 Ko</td><td>noyau du système d'exploitation (RMX86), support du langage PL/MTC,
routines utilitaires</td></tr>
<tr><td><b>EPROM programme</b></td><td><b>2 × 64 Ko</b></td><td>programme MTC compilé, routines PL/M de mesure ou de
calcul, gestion vidéo (GEM)</td></tr>
<tr><td>RAM</td><td>48 Ko</td><td>variables du programme (perdues à la coupure)</td></tr>
<tr><td>NVR</td><td>16 Ko, sauvegardés par pile</td><td>ce qui doit rester à la coupure : registres, flags…</td></tr>
</table>
<h3>2) Organisation de la mémoire (exemple, exécuteur EXCV07)</h3>
""" + _TABLE + r"""
<tr><th>Adresses</th><th>Contenu</th></tr>
<tr><td>F8000H – FFFFFH</td><td>pré-configuration RMX86</td></tr>
<tr><td>E0000H – F75DAH</td><td>exécuteur EXCV07</td></tr>
<tr><td>D5000H – DFFFFH</td><td>routines utilisateur (GEM) : écrans, liaisons série, pointeurs</td></tr>
<tr><td><b>C0000H – D4FFFH</b></td><td><b>code MTC</b> (le programme compilé)</td></tr>
<tr><td>11000H …</td><td>mémoire vidéo auxiliaire</td></tr>
<tr><td>10000H – 10FFFH</td><td>mémoire vidéo principale</td></tr>
<tr><td>08000H – 0FFFFH</td><td>RMX86</td></tr>
<tr><td>04000H – 07FFFH</td><td>RAM non volatile (NVR)</td></tr>
<tr><td>03900H – 03FFFH</td><td>RAM utilisateur</td></tr>
<tr><td>01040H – 0383FH</td><td>RAM exécuteur</td></tr>
</table>
""" + _NOTE.format(r"""<b>Lien avec MTC Notepad</b> : la barre d'état indique l'adresse de début du .HEX et les EPROM à
programmer. Programme à <b>C0000H</b> → <b>2 × 27C512</b> (paire / impaire) : c'est la zone « code MTC » ci-dessus ;
programme à <b>80000H</b> → <b>2 × 27C010</b> : cartes à grande mémoire (CMC26). Le programmateur d'EPROM doit accepter
les 2708 à 27C512, et jusqu'à 1 Mo pour les cartes CMC26.""") + r"""
<p>Sur MTC80, le .HEX commence à <b>8000H</b> et se grave dans <b>2 × 27C512</b> (n° 1 et n° 2).</p>
""" + r"""
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>À retenir</b><br>
1) MTC86 : programme compilé à C0000H (2 × 27C512) ou 80000H (2 × 27C010, cartes CMC26), EPROM paire / impaire.<br>
2) MTC80 : programme à 8000H, 2 × 27C512 (n° 1 et n° 2).<br>
3) L'adresse de début et les EPROM à programmer sont affichées dans la barre d'état.</td></tr></table>
"""),

    ("mtc8086-nm", "Moteurs numériques (cartes NM)", r"""
<p>Un moteur pas à pas ou à courant continu ne se commande pas comme une électrovanne : une carte <b>NM</b>
(<i>Numeric Motor</i>) reçoit position et vitesse, pilote le moteur, et renvoie au MTC un flag quand le mouvement est
fini. Une carte commande 1 ou 2 moteurs, séparément ou ensemble.</p>
""" + _TABLE + r"""
<tr><th>Variable</th><th>Rôle</th></tr>
<tr><td><code>DPn/LPn</code></td><td><b>Position visée</b>. Le moteur va vers DP ; quand le compteur DC = DP il s'arrête et
<b>LP</b> passe à 1. Charger un nouveau DP remet LP à 0.</td></tr>
<tr><td><code>DVn/LVn</code></td><td><b>Vitesse</b>. Charger DV <b>lance</b> le moteur vers DP ; à l'arrêt DV revient à 0 et
<b>LV</b> passe à 1. <code>DV1=0</code> arrête le moteur avec décélération. Le premier DV du programme (à
l'initialisation) fixe la <b>vitesse maximale</b>.</td></tr>
<tr><td><code>DCn</code></td><td>Compteur de position (suit le moteur, se lit et se charge ; le charger ne fait pas bouger le
moteur)</td></tr>
<tr><td><code>DQn/LQn</code></td><td>Position intermédiaire : LQ passe à 1 au passage, sans arrêt</td></tr>
<tr><td><code>DAn</code>, <code>DBn/LBn</code></td><td>Commande adaptative : réduction de vitesse (DA) ou arrêt (DB,
NM2 seulement) selon une entrée analogique (« gap eliminator » des rectifieuses) ; NM3 : DAP, DAI, DAD (régulation
PID)</td></tr>
<tr><td><code>DSn</code>, <code>DDn</code></td><td>Vitesse start / stop, constante d'accélération / décélération
(initialisation)</td></tr>
<tr><td><code>DRn</code>, <code>DLn</code>, <code>DMn</code></td><td>NM3 : résolution, « règle » (position de référence et
course maximale)</td></tr>
<tr><td><code>MSn</code></td><td>Validation du moteur (participe ou non au mouvement). <b>Ce n'est ni un départ ni un arrêt.</b>
Mémorisé comme une sortie.</td></tr>
<tr><td><code>MFn</code>, <code>MRn</code>, <code>MPn</code></td><td>Manuel avant / arrière, dépassement de DP en manuel</td></tr>
<tr><td><code>ENn</code></td><td>Défauts de la carte (aucun moteur validé, commande reçue en mouvement, erreur de
position, dépassement de compteur…)</td></tr>
</table>
<h3>1) Un mouvement type</h3>
<pre>1T3         MS1         moteur 1 validé
            DP1=R101    position visée
            DV1=R102    vitesse : le moteur part
1T3 &amp; LP1 &amp; LV1   1T4   en position et arrêté</pre>
""" + _WARN.format(r"""Avec la carte <b>NM2</b>, toute commande autre que <code>DVn=0</code> est interdite tant que le
moteur tourne (LV à 0) : la carte répond par un code d'erreur et force DV à 0. Attendre <code>LV</code> avant de charger
une nouvelle position.""") + r"""
<p>Déclarations (exemple NM2 à l'adresse 44) : <code>MS1 44/NM/00</code>, <code>DC1 44/NM/22</code>,
<code>DP1/LP1 44/NM/23</code>, <code>DQ1/LQ1 44/NM/24</code>, <code>DV1/LV1 44/NM/26</code>. Une deuxième carte
continue la numérotation (DP2, MS3…) avec une autre adresse.</p>
"""),

    ("mtc8086-tools", "Outils et compilation", r"""
<p>Les outils d'origine sont ceux qui se trouvent dans <code>V30_root</code> ; MTC Notepad les exécute tels quels
(<a href="#compile">Compiler un programme</a>). Voici à quoi sert chacun.</p>
""" + _TABLE + r"""
<tr><th>Outil</th><th>Rôle</th></tr>
<tr><td>AEDIT</td><td>Éditeur de texte Intel (programmes MTC, PL/M…) — remplacé par MTC Notepad</td></tr>
<tr><td>UDI</td><td><i>Universal Development Interface</i> : fait tourner sous DOS les outils Intel (compilateurs,
OH80 / OH86)</td></tr>
<tr><td>UDISIS</td><td>Simule l'environnement des anciens systèmes Intel MDS pour compiler les plus vieux programmes 8 bits</td></tr>
<tr><td>MCO, MCO80</td><td>Compilateurs MTC80 (MCO sous UDI / UDISIS)</td></tr>
<tr><td>MCO86</td><td>Compilateur MTC86</td></tr>
<tr><td>OH80, OH86</td><td>Conversion du code objet en fichier <b>.HEX</b> (8 et 16 bits) pour le programmateur d'EPROM</td></tr>
<tr><td>PLM80, PLM86</td><td>Compilateurs des routines en PL/M (le langage évolué d'Intel : mesure, calcul, écrans)</td></tr>
<tr><td>LINK, LINK86</td><td>Éditeurs de liens : assemblent les objets PL/M et les bibliothèques</td></tr>
<tr><td>LOCATE, LOC86</td><td>Placent le code et les données aux adresses absolues voulues</td></tr>
<tr><td>GENTAB</td><td>MTC86 : crée la table des adresses des routines PL/M appelées par le programme MTC
(CALLI / CALLA)</td></tr>
</table>
<h3>1) En 8 bits (MTC80)</h3>
<pre>DEL PROG.OBJ
DEL PROG.HEX
UDISIS                  chargement de UDISIS
MCO PROG.MTC EXCV94     compilation avec l'exécuteur EXCV94
EXIT
OH80 PROG.OBJ           objet → .HEX</pre>
<p>Avec MCO80 sous UDI : <code>MCO80 PROG.MTC &lt;exécuteur&gt;</code> puis <code>OH80 PROG.OBJ</code>.</p>
<h3>2) En 16 bits (MTC86), avec des routines PL/M</h3>
<ol>
<li><b>ATTACH</b> : noms logiques vers les dossiers de V30_root (<code>:SYS:</code>, <code>:LIB:</code>,
<code>:UTIL:</code>, <code>:INC:</code>…).</li>
<li><b>PLM86</b> sur chaque routine <code>.P86</code>.</li>
<li><b>LINK86</b> des objets avec <code>MTCUTIL.LIB</code> et <code>CEL87.LIB</code> → <code>GEMxxx.OBJ</code>.</li>
<li><b>SUBMIT</b> <code>:SYS:EX_V07(GEMxxx)</code> : lien et placement avec l'exécuteur EXCV07.</li>
<li><b>GENTAB</b> : table d'adresses des routines (<code>XGEMxxx.TAB</code>).</li>
<li><b>MCO86</b> <code>MTCxxx.MTC XGEMxxx</code> : compilation du programme MTC avec cette table.</li>
<li><b>OH86</b> sur <code>MTCxxx.OBJ</code> et <code>GEMxxx.86</code> → fichiers .HEX à graver.</li>
</ol>
<p>C'est ce que font les scripts <code>GENxxx.CSD</code> / <code>.BAT</code> des dossiers de programmes ; voir aussi
<a href="#compile-cmd">Commandes</a> et <a href="#compile-env">Environnement RTCS/UDI ou DOS</a>.</p>
"""),

    ("mtc8086-safety", "Sécurité et modes de marche", r"""
<h3>1) Watchdog (chien de garde)</h3>
<p>Rien ne garantit qu'un processeur exécute toujours ce qu'on attend de lui : boucle sans fin dans un programme,
composant défaillant… Le MTC active donc régulièrement une sortie surveillée par un <b>relais de contrôle de
fréquence</b>. Si les impulsions cessent, le relais retombe et <b>coupe la puissance</b> (la « préparation »).
Déclaration : <code>WD1 28/WD/01</code>.</p>
<h3>2) Préparation (mise en puissance)</h3>
<p>Partie commande et partie opérative sont alimentées <b>séparément</b> : à la mise sous tension, seul l'automate est
alimenté. La puissance n'est donnée que si :</p>
<ul>
<li>le relais <b>watchdog</b> est collé ;</li>
<li>les relais de sécurité des <b>carters</b> sont collés ;</li>
<li>les <b>arrêts d'urgence</b> sont déverrouillés ;</li>
<li>le commutateur est en position <b>manuelle</b> ;</li>
</ul>
<p>et que l'opérateur appuie sur le bouton lumineux <b>blanc</b> de préparation. L'auto-maintien tient tant que les
trois premières conditions restent vraies.</p>
<h3>3) Modes de marche (standard Saint-Cyr)</h3>
""" + _TABLE + r"""
<tr><th>Commande</th><th>Rôle</th></tr>
<tr><td>Commutateur <b>Manuel</b></td><td>Mouvements manuels seulement ; aucune suite automatique</td></tr>
<tr><td>Commutateur <b>Fin de cycle</b></td><td>Termine le cycle en cours et remet la machine en conditions de départ ;
passage obligé avant le manuel ; permet la remise en position d'origine (bouton <b>vert</b>) et le cycle par cycle
(bouton <b>bleu</b>)</td></tr>
<tr><td>Commutateur <b>Automatique</b></td><td>Avec le bouton bleu : cycles automatiques</td></tr>
<tr><td>Bouton lumineux <b>vert</b></td><td>Mise en conditions de départ cycle</td></tr>
<tr><td>Bouton lumineux <b>bleu</b></td><td>Départ des cycles</td></tr>
<tr><td>Boutons <b>manuel +</b> / <b>manuel −</b></td><td>Avec le mouvement choisi à l'écran : mouvements manuels</td></tr>
<tr><td>Arrêt d'urgence <b>rouge</b>, à verrouillage</td><td>—</td></tr>
</table>
"""),

    ("mtc8086-method", "Méthode et conventions", r"""
<h3>1) Démarche</h3>
<ol>
<li><b>Cahier des charges</b>, puis <b>analyse</b> : liste des entrées / sorties, du matériel, <b>grafcets</b> (et
algorithmes pour les routines PL/M).</li>
<li><b>Déclarations</b> à partir des grilles de réservation (registres, flags, SA…).</li>
<li><b>Programme</b> : la partie combinatoire (défauts, commandes manuelles, initialisation, conditions de départ
cycle) puis la partie séquentielle, traduction directe des grafcets.</li>
</ol>
<h3>2) Noms des variables</h3>
""" + _TABLE + r"""
<tr><th>Entrées</th><th>Sorties</th></tr>
<tr><td><code>SQ</code> capteur (présence pièce, fin de course) · <code>SB</code> bouton poussoir · <code>SA:n</code>
commutateur à positions · <code>SM:n</code> commutateur de commande manuelle · <code>SK</code> contact de relais ·
<code>SP</code> pressostat · <code>SL</code> niveau</td>
<td><code>KA</code> relais auxiliaire · <code>KM</code> relais de puissance · <code>KL</code> relais bistable ·
<code>YV</code> électrovanne · <code>YA</code> / <code>YB</code> / <code>YC</code> / <code>YH</code> électroaimant,
frein, embrayage, plateau · <code>HL</code> voyant</td></tr>
</table>
<p>Quand un MTC pilote plusieurs machines autonomes, chaque machine est un <b>module</b> et une lettre le repère dans
les noms (<code>SQA1</code>, <code>YVB3</code>…). Commentaire de déclaration : pour un capteur, <b>ce qui
l'actionne</b> ; pour un actionneur, <b>ce qu'il provoque</b>.</p>
<h3>3) Recommandations</h3>
<ul>
<li><b>Un groupe d'instructions par étape</b> : l'étape seule avec son titre, ses actions, puis les conditions de passage aux étapes
suivantes. Ne pas enchaîner des « sous-séquences » dans une même étape.</li>
<li><b>Séquentiel plutôt que combinatoire</b> quand on a le choix ; garder la <b>forme canonique</b> des équations
(ne pas les « réduire » par de Morgan au détriment de la lisibilité) ; peu de parenthèses (un niveau).</li>
<li><b>Flags L</b> : pour transmettre l'état d'une séquence à une autre, mémoriser un événement ou échanger avec une
routine. Ne pas poser un flag avec un autre flag comme condition, ni s'en servir pour économiser des conditions.
Indiquer en commentaire d'où il vient partout où il est testé.</li>
<li><b>Ne pas tester un flag dans l'étape où il est posé ou remis à 0</b> (sauf LP, LQ, LV, LT, LR) : la file FIFO
donnerait des résultats déroutants.</li>
<li><b>Lier deux séquences</b> par l'étape de l'autre (<code>2T4 &amp; 1T4</code>) ou, mieux, par un flag posé dans
l'étape déclenchante : la séquence reste réutilisable. Mettre la référence en commentaire des deux côtés
(<code>L150 ⇥ ref 2T5</code>).</li>
<li><b>Séquences principales et secondaires</b> clairement séparées (sur une rectifieuse, le taillage 5T dépend du
cycle automatique 1T). Une séquence peut servir de <b>sous-programme</b> : l'appelante l'attend à son étape 0
(<code>4T1 &amp; 5T0 → 4T2</code> puis <code>4T2 &amp; 5T0 → 4T3</code>).</li>
</ul>
<h3>4) Repérage du câblage</h3>
""" + _TABLE + r"""
<tr><th>Élément</th><th>Repère</th><th>Exemple</th></tr>
<tr><td>Armoire (interface, puissance…)</td><td>N + module + numéro</td><td>NC50</td></tr>
<tr><td>Boîtier de dérivation</td><td>XT + module + numéro</td><td>XTC1</td></tr>
<tr><td>Moteur</td><td>M + module + numéro</td><td>—</td></tr>
<tr><td>Câble</td><td>W + module + numéro</td><td>WC62</td></tr>
</table>
<p>Les entrées / sorties, claviers et écrans se raccordent par <b>prises</b> quand l'automate n'est pas solidaire de
la machine (et à plus forte raison quand un même automate commande plusieurs machines). Voir aussi
<a href="#mtc-style">Écrire un programme MTC maintenable</a>.</p>
"""),
]

MTC8086_EN = [
    ("mtc8086", "The MTC family", r"""
<p>In the early 1980s the SKF group wrote a controller specification that no product on the market met: it developed
the <b>MTC</b> (<i>Machine Tool Control</i>), with its <b>PL/MTC</b> language, compiler and executor. The system relies
on the Intel bus and software (Multibus, RMX) and on SKF / LMT interface boards.</p>
""" + _TABLE + r"""
<tr><th>Model</th><th>Processor, bus</th><th>Capacity</th><th>Notes</th></tr>
<tr><td><b>MTC80</b></td><td>8085 (8-bit), Multibus I, RMX I</td><td>—</td><td>The original; obsolete, replaced by the
MTC86 or MTC88</td></tr>
<tr><td>MTC-MICRO</td><td>8085 (8-bit), “Matrix” bus</td><td>—</td><td>Low-cost version, little developed; obsolete</td></tr>
<tr><td><b>MTC86</b></td><td>80186 at 8 MHz (16-bit), Multibus I, RMX86</td><td>up to 256 inputs (24 V or NAMUR), 256
outputs 24 V (0.4 to 2 A depending on the board), stepping and DC motors, analog I/O</td><td>Since 1988</td></tr>
<tr><td><b>MTC88</b></td><td>8088 (16-bit), PC bus</td><td>112 inputs, 56 outputs</td><td>Since 1990</td></tr>
<tr><td><b>MTC90</b></td><td>80188, compact</td><td>24 inputs, 24 outputs</td><td>Small applications, 1992: see the
<a href="#mtc90">MTC90 controller</a> chapter</td></tr>
</table>
<p><b>Typical applications</b>: MTC86 — grinding, turning and pairing machines; MTC88 — measuring, honing and assembly
machines; MTC90 — washing machines, Flex-link conveyors, inspection machines.</p>
<h3>1) What stays the same across models</h3>
<ul>
<li>Programs are <b>close to 100 % compatible</b>: a program written for an MTC80 runs on an MTC86 or MTC88 with no or
very few changes. The 16-bit models add features to the language (<a href="#mtc8086-diff">differences</a>).</li>
<li>The <b>MTC compiler</b> (single pass: hence the declarations first) turns the program into tables; the <b>MTC
executor</b>, a kind of interpreter, works on those tables. Tables and executor are in EPROM (FLASH on the MTC90).</li>
<li>Operation is <b>event-driven</b>: a condition is evaluated only when one of its variables changes
(<a href="#mtc-principe">working principle</a>).</li>
<li>The MTC program has <b>two equally important roles</b>: describing the machine cycle to the compiler, and being
the <b>maintenance documentation</b>. Hence the importance of comments.</li>
</ul>
""" + _TOC_EN + r"""
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Remember</b><br>
1) An MTC80 program runs on an MTC86 / MTC88 almost unchanged; the reverse needs checks.<br>
2) The compiler produces <b>tables</b>; the MTC executive works on them, in <b>event-driven</b> mode.<br>
3) The program is also the <b>maintenance documentation</b> of the machine.</td></tr></table>
"""),

    ("mtc8086-diff", "MTC80 (8-bit) and MTC86 (16-bit): differences", r"""
<h3>1) System limits</h3>
""" + _TABLE + r"""
<tr><th>Item</th><th>MTC80</th><th>MTC86</th></tr>
<tr><td>Declared variables</td><td>750</td><td>1500</td></tr>
<tr><td>Variable references in conditions</td><td>2800</td><td>6000</td></tr>
<tr><td>Sequences / steps per sequence</td><td>30 / 100</td><td>100 / 100</td></tr>
<tr><td>Steps in total</td><td>800 (500 according to the manual)</td><td>1500</td></tr>
<tr><td>Step references</td><td>350</td><td>1500</td></tr>
<tr><td>SA selectors</td><td>100</td><td>100</td></tr>
<tr><td>R registers</td><td>256</td><td>512</td></tr>
<tr><td>E event flags</td><td>256</td><td>512</td></tr>
<tr><td>L flags (including LR, LT, LP, LV, SA, EN)</td><td>256</td><td>768</td></tr>
<tr><td>D numeric variables (excluding registers)</td><td>256</td><td>256</td></tr>
<tr><td>Bit or matrix inputs / outputs</td><td>256 / 256</td><td>256 / 256</td></tr>
<tr><td>Terms in one condition</td><td>30</td><td>30</td></tr>
<tr><td>Interface boards</td><td>20</td><td>20</td></tr>
<tr><td>Numeric range</td><td>± 999999</td><td>± 999999.999</td></tr>
<tr><td>Application code / texts</td><td>64 KB</td><td>64 KB of texts at most</td></tr>
</table>
<p>These are the figures of the period documents; later MTC86 executor versions go further on some points (for
example 1000 registers, 256 timers: see <a href="#mtc-temps">timers</a>).</p>
<h3>2) What the MTC80 does not accept</h3>
""" + _TABLE + r"""
<tr><th>Writing</th><th>MTC80</th><th>MTC86 / MTC88</th></tr>
<tr><td>Negated step <code>\1T5</code> in a condition</td><td>no</td><td>yes</td></tr>
<tr><td><code>\</code> before a parenthesis: <code>\(SQ1 # SQ2)</code></td><td>no</td><td>yes</td></tr>
<tr><td>Compare in a condition: <code>SQ1 &amp; (R100&gt;1000)</code></td><td>no</td><td>yes (passive)</td></tr>
<tr><td>Calculations</td><td><code>+</code> and <code>-</code> only, 6 digits; a negative result sets <b>L9</b> (to be
reset by the program before the calculation)</td><td><code>+ - * /</code>, ± 999999.999; no parentheses nor negative
constant after an operator; overflow → −2147483.648 and E004</td></tr>
<tr><td>Literal flag name: <code>L100/AUTO</code></td><td>no</td><td>yes (2 to 6 characters)</td></tr>
<tr><td>Routine call</td><td><code>CALLI(REGMUL)</code>: fixed parameters in agreed registers (<code>R40=R100</code>,
<code>R41=R101</code>, then the call; result in R40)</td><td><code>CALLI_DEMO(R100,R101,5;R400,L150)</code>: inputs;
outputs</td></tr>
<tr><td>Timer time base</td><td>1/100 s: <code>DT100=100</code> = 1 s</td><td>1 s: <code>DT100=1.000</code> = 1 s</td></tr>
<tr><td>Software timers (no board)</td><td>64, decremented by 2 every 20 ms</td><td>200 (later 256), true 10 ms step</td></tr>
<tr><td>Displayed text (between quotes in the declaration comment)</td><td>E, SA and R only</td><td>all variables (63
characters max)</td></tr>
<tr><td>Interrupts during an evaluation</td><td>ignored, kept pending on the boards</td><td>queued by the executor,
handled in order</td></tr>
<tr><td>Diagnostic aid (trace of L, E and step changes)</td><td>no</td><td>yes</td></tr>
</table>
""" + _WARN.format(r"""Moving a program from an MTC86 to an MTC80 therefore requires checking these writings; the other way
(80 → 86) only the <b>timer time base</b> changes: <code>DT1=200</code> was 2 s on an MTC80, it would be 200 s on an
MTC86.""") + r"""
<h3>3) Reserved for the system</h3>
<ul>
<li>Flags <b>L0 to L99</b>, event flags <b>E0 to E99</b>, registers <b>R0 to R99</b>: reserved or standardised.</li>
<li>Registers that cannot be changed while running: <b>R248 to R255</b> (8-bit), <b>R480 to R511</b> (16-bit).</li>
<li>Kept at power-off: L flags, R registers, SA selectors. Reset at power-on: sequences (all at step 0) and E flags.</li>
<li>Names: <b>6 characters at most</b>; a colon is allowed only if the name starts with S (<code>SA1:2</code>).</li>
</ul>
""" + r"""
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Remember</b><br>
1) The MTC80 computes with <b>integers</b>, with + and - only, without comparison in a condition.<br>
2) Time base: 1/100 s on MTC80, 1 s on MTC86 (<code>DT1=200</code> = 2 s on MTC80, 200 s on MTC86).<br>
3) L flags, registers and SA are kept at power-off; sequences and E flags are reset.</td></tr></table>
"""),

    ("mtc8086-hw", "Hardware and boards", r"""
<h3>1) CPU boards</h3>
""" + _TABLE + r"""
<tr><th>Model</th><th>Board</th><th>Features</th></tr>
<tr><td>MTC80</td><td>SBC 80/24 (Intel)</td><td>8085 at 2.4 or 4.8 MHz, 2 SBX connectors, up to 32 KB PROM, RS232 link,
NVR1:1 board for non-volatile RAM</td></tr>
<tr><td>MTC80</td><td>CMC02 (Efisystème)</td><td>same processor, 2716 to 27128 EPROMs (4 to 60 KB), 2 serial links</td></tr>
<tr><td>MTC80</td><td>CP1:1, CP1:2 (LMT)</td><td>copy of the 80/24 with the MIO1:1 (Matrix bus) and NVR1:1 functions</td></tr>
<tr><td>MTC86</td><td>iSBC 186/03A (Intel)</td><td>80186 at 8 MHz, 8087-1 coprocessor, 2 serial links (printer for screen
copies, communication), SBX351 / SBX354 option for 2 more links, SBX350 for the keyboard, SBC341 for 32 KB more RAM</td></tr>
<tr><td>MTC86</td><td>CMC26 (Efisystème)</td><td>80186 too, much larger memory (EPROM up to 1 MB)</td></tr>
</table>
<h3>2) Interface boards</h3>
""" + _TABLE + r"""
<tr><th>Function</th><th>Boards</th><th>Good to know</th></tr>
<tr><td>Bit inputs (BI)</td><td>BI1:1 (LMT), Atelec, Efisystème: 32 inputs</td><td>24 V “switch” or NAMUR sensors; the
board has 3 zones (index 0–7, 8–15, 16–31), each strapped for switch or NAMUR; the board detects every change and
interrupts the processor. BID1:1: input display module.</td></tr>
<tr><td>Bit outputs (BO)</td><td>BO1:1, BO2:1, BO3; S2SE board on MTC86 (32 outputs up to 400 mA)</td><td>24 V; BO3: 32
outputs 2 A, protected against overheating and short-circuits, with automatic error message on MTC86. Outputs are
<b>latched</b> by the board. BOD1:1: display module.</td></tr>
<tr><td>Keyboard / display</td><td>KD1:1 (not isolated), KD2:1 (optocoupled); displays KDD1 (40 characters), KDD2 /
KDD3 (2 × 40); keyboards KDK1:1, MKK; Matrox video 25 × 80</td><td>The KD board also carries the <b>6 hardware
timers</b> (step strapped: 1, 10, 100 ms or 1 s; 2 counters with isolated inputs for event counting) and the
<b>watchdog</b>. Declarations: <code>KD1 26/KD/00</code>, <code>WD1 28/WD/01</code>, <code>DT1/LT1 16/TM/00</code>.</td></tr>
<tr><td>Numeric motors (NM)</td><td>NM1 (obsolete), NM2 (MTC80), NM3 (MTC86); amplifiers NMP1 (stepping), NMP2 (DC);
NMD1 display; NMO1 isolation</td><td>1 or 2 motors per board: <a href="#mtc8086-nm">Numeric motors</a></td></tr>
<tr><td>Analog</td><td>Burr-Brown 8418B (32 inputs 12-bit), 8418A0 (same + outputs), 8316 (12-bit outputs)</td><td>—</td></tr>
<tr><td>Push-buttons and lamps</td><td>Matrix bus (MIO1 on the CPU board, MPB1 modules of 8 buttons)</td><td>Variables
<code>xx/MI/yy</code> and <code>xx/MO/yy</code></td></tr>
</table>
<h3>3) Addresses in declarations</h3>
<p><code>SQ1 ⇥ 32/BI/00 ⇥ comment</code>: board address <b>32</b> (set by straps on the board connector), type
<b>BI</b>, index <b>00</b> (connector pin, 0 to 31). Input boards start at address 32, output boards at 128 (common
16-bit examples: <code>131/BO/…</code>, <code>136/BO/…</code>). Two boards of the same type have different addresses.
On the MTC86, <b>every input and output of a board must be declared</b>, even unused ones (under a spare name).</p>
"""),

    ("mtc8086-mem", "MTC86 memory and EPROMs", r"""
<h3>1) On the iSBC 186/03A board</h3>
""" + _TABLE + r"""
<tr><th>Memory</th><th>Size</th><th>Contents</th></tr>
<tr><td>Executor EPROM</td><td>2 × 64 KB</td><td>operating system kernel (RMX86), PL/MTC language support, utility
routines</td></tr>
<tr><td><b>Program EPROM</b></td><td><b>2 × 64 KB</b></td><td>compiled MTC program, PL/M measuring or calculation
routines, video handling (GEM)</td></tr>
<tr><td>RAM</td><td>48 KB</td><td>program variables (lost at power-off)</td></tr>
<tr><td>NVR</td><td>16 KB, battery-backed</td><td>what must survive power-off: registers, flags…</td></tr>
</table>
<h3>2) Memory layout (example, EXCV07 executor)</h3>
""" + _TABLE + r"""
<tr><th>Addresses</th><th>Contents</th></tr>
<tr><td>F8000H – FFFFFH</td><td>RMX86 pre-configuration</td></tr>
<tr><td>E0000H – F75DAH</td><td>EXCV07 executor</td></tr>
<tr><td>D5000H – DFFFFH</td><td>user routines (GEM): screens, serial links, pointers</td></tr>
<tr><td><b>C0000H – D4FFFH</b></td><td><b>MTC code</b> (the compiled program)</td></tr>
<tr><td>11000H …</td><td>auxiliary video memory</td></tr>
<tr><td>10000H – 10FFFH</td><td>main video memory</td></tr>
<tr><td>08000H – 0FFFFH</td><td>RMX86</td></tr>
<tr><td>04000H – 07FFFH</td><td>non-volatile RAM (NVR)</td></tr>
<tr><td>03900H – 03FFFH</td><td>user RAM</td></tr>
<tr><td>01040H – 0383FH</td><td>executor RAM</td></tr>
</table>
""" + _NOTE.format(r"""<b>Link with MTC Notepad</b>: the status bar shows the .HEX start address and the EPROMs to burn.
Program at <b>C0000H</b> → <b>2 × 27C512</b> (even / odd): this is the “MTC code” area above; program at <b>80000H</b> →
<b>2 × 27C010</b>: large-memory boards (CMC26). The EPROM programmer must accept 2708 to 27C512, and up to 1 MB for CMC26
boards.""") + r"""
<p>On an MTC80, the .HEX starts at <b>8000H</b> and is burnt into <b>2 × 27C512</b> (no. 1 and no. 2).</p>
""" + r"""
<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td><b>Remember</b><br>
1) MTC86: compiled program at C0000H (2 × 27C512) or 80000H (2 × 27C010, CMC26 boards), even / odd EPROMs.<br>
2) MTC80: program at 8000H, 2 × 27C512 (no. 1 and no. 2).<br>
3) The start address and the EPROMs to program are shown in the status bar.</td></tr></table>
"""),

    ("mtc8086-nm", "Numeric motors (NM boards)", r"""
<p>A stepping or DC motor is not driven like a solenoid valve: an <b>NM</b> board (<i>Numeric Motor</i>) receives
position and speed, drives the motor and sends a flag back to the MTC when the move is over. One board drives 1 or 2
motors, separately or together.</p>
""" + _TABLE + r"""
<tr><th>Variable</th><th>Role</th></tr>
<tr><td><code>DPn/LPn</code></td><td><b>Target position</b>. The motor moves towards DP; when the counter DC = DP it stops
and <b>LP</b> goes to 1. Loading a new DP resets LP.</td></tr>
<tr><td><code>DVn/LVn</code></td><td><b>Speed</b>. Loading DV <b>starts</b> the motor towards DP; when stopped DV goes back
to 0 and <b>LV</b> goes to 1. <code>DV1=0</code> stops the motor with deceleration. The first DV in the program (at
initialisation) sets the <b>maximum speed</b>.</td></tr>
<tr><td><code>DCn</code></td><td>Position counter (follows the motor, can be read and loaded; loading it does not move
the motor)</td></tr>
<tr><td><code>DQn/LQn</code></td><td>Intermediate position: LQ goes to 1 when passed, without stopping</td></tr>
<tr><td><code>DAn</code>, <code>DBn/LBn</code></td><td>Adaptive control: speed reduction (DA) or stop (DB, NM2 only)
from an analog input (grinding “gap eliminator”); NM3: DAP, DAI, DAD (PID loop)</td></tr>
<tr><td><code>DSn</code>, <code>DDn</code></td><td>Start / stop speed, acceleration / deceleration constant
(initialisation)</td></tr>
<tr><td><code>DRn</code>, <code>DLn</code>, <code>DMn</code></td><td>NM3: resolution, “ruler” (reference position and
maximum range)</td></tr>
<tr><td><code>MSn</code></td><td>Motor enable (takes part in the move or not). <b>Neither a start nor a stop.</b> Latched
like an output.</td></tr>
<tr><td><code>MFn</code>, <code>MRn</code>, <code>MPn</code></td><td>Manual forward / reverse, DP overpass in manual</td></tr>
<tr><td><code>ENn</code></td><td>Board faults (no motor enabled, command received while moving, position error,
counter overflow…)</td></tr>
</table>
<h3>1) A typical move</h3>
<pre>1T3         MS1         motor 1 enabled
            DP1=R101    target position
            DV1=R102    speed: the motor starts
1T3 &amp; LP1 &amp; LV1   1T4   in position and stopped</pre>
""" + _WARN.format(r"""With the <b>NM2</b> board, any command other than <code>DVn=0</code> is forbidden while the motor
runs (LV at 0): the board answers with an error code and forces DV to 0. Wait for <code>LV</code> before loading a new
position.""") + r"""
<p>Declarations (example NM2 at address 44): <code>MS1 44/NM/00</code>, <code>DC1 44/NM/22</code>,
<code>DP1/LP1 44/NM/23</code>, <code>DQ1/LQ1 44/NM/24</code>, <code>DV1/LV1 44/NM/26</code>. A second board continues
the numbering (DP2, MS3…) with another address.</p>
"""),

    ("mtc8086-tools", "Tools and compilation", r"""
<p>The original tools are the ones in <code>V30_root</code>; MTC Notepad runs them as they are
(<a href="#compile">Compiling a program</a>). Here is what each one does.</p>
""" + _TABLE + r"""
<tr><th>Tool</th><th>Role</th></tr>
<tr><td>AEDIT</td><td>Intel text editor (MTC programs, PL/M…) — replaced by MTC Notepad</td></tr>
<tr><td>UDI</td><td><i>Universal Development Interface</i>: runs the Intel tools (compilers, OH80 / OH86) under DOS</td></tr>
<tr><td>UDISIS</td><td>Simulates the old Intel MDS environment to compile the oldest 8-bit programs</td></tr>
<tr><td>MCO, MCO80</td><td>MTC80 compilers (MCO under UDI / UDISIS)</td></tr>
<tr><td>MCO86</td><td>MTC86 compiler</td></tr>
<tr><td>OH80, OH86</td><td>Convert object code into a <b>.HEX</b> file (8 and 16-bit) for the EPROM programmer</td></tr>
<tr><td>PLM80, PLM86</td><td>Compilers for PL/M routines (Intel's high-level language: measuring, calculation, screens)</td></tr>
<tr><td>LINK, LINK86</td><td>Linkers: put PL/M objects and libraries together</td></tr>
<tr><td>LOCATE, LOC86</td><td>Place code and data at the wanted absolute addresses</td></tr>
<tr><td>GENTAB</td><td>MTC86: builds the address table of the PL/M routines called by the MTC program (CALLI / CALLA)</td></tr>
</table>
<h3>1) 8-bit (MTC80)</h3>
<pre>DEL PROG.OBJ
DEL PROG.HEX
UDISIS                  load UDISIS
MCO PROG.MTC EXCV94     compile with the EXCV94 executor
EXIT
OH80 PROG.OBJ           object → .HEX</pre>
<p>With MCO80 under UDI: <code>MCO80 PROG.MTC &lt;executor&gt;</code> then <code>OH80 PROG.OBJ</code>.</p>
<h3>2) 16-bit (MTC86), with PL/M routines</h3>
<ol>
<li><b>ATTACH</b>: logical names to the V30_root folders (<code>:SYS:</code>, <code>:LIB:</code>, <code>:UTIL:</code>,
<code>:INC:</code>…).</li>
<li><b>PLM86</b> on each <code>.P86</code> routine.</li>
<li><b>LINK86</b> of the objects with <code>MTCUTIL.LIB</code> and <code>CEL87.LIB</code> → <code>GEMxxx.OBJ</code>.</li>
<li><b>SUBMIT</b> <code>:SYS:EX_V07(GEMxxx)</code>: link and locate with the EXCV07 executor.</li>
<li><b>GENTAB</b>: routine address table (<code>XGEMxxx.TAB</code>).</li>
<li><b>MCO86</b> <code>MTCxxx.MTC XGEMxxx</code>: compile the MTC program with that table.</li>
<li><b>OH86</b> on <code>MTCxxx.OBJ</code> and <code>GEMxxx.86</code> → .HEX files to burn.</li>
</ol>
<p>This is what the <code>GENxxx.CSD</code> / <code>.BAT</code> scripts of the program folders do; see also
<a href="#compile-cmd">Commands</a> and <a href="#compile-env">RTCS/UDI or DOS environment</a>.</p>
"""),

    ("mtc8086-safety", "Safety and operating modes", r"""
<h3>1) Watchdog</h3>
<p>Nothing guarantees that a processor always does what is expected of it: endless loop in a program, failed
component… The MTC therefore pulses an output regularly, watched by a <b>pulse-frequency relay</b>. If the pulses stop,
the relay drops and <b>cuts the power</b> (the “preparation”). Declaration: <code>WD1 28/WD/01</code>.</p>
<h3>2) Preparation (power on)</h3>
<p>Control and operative parts are powered <b>separately</b>: at switch-on only the controller is powered. Power is
given only if:</p>
<ul>
<li>the <b>watchdog</b> relay is energised;</li>
<li>the <b>guard</b> safety relays are energised;</li>
<li>the <b>emergency stops</b> are released;</li>
<li>the selector is on <b>manual</b>;</li>
</ul>
<p>and the operator presses the <b>white</b> illuminated preparation button. The self-hold stays as long as the first
three conditions remain true.</p>
<h3>3) Operating modes (Saint-Cyr standard)</h3>
""" + _TABLE + r"""
<tr><th>Control</th><th>Role</th></tr>
<tr><td>Selector <b>Manual</b></td><td>Manual moves only; no automatic sequence</td></tr>
<tr><td>Selector <b>End of cycle</b></td><td>Finishes the current cycle and brings the machine back to start conditions;
required before manual; allows return to home position (<b>green</b> button) and cycle by cycle (<b>blue</b>
button)</td></tr>
<tr><td>Selector <b>Automatic</b></td><td>With the blue button: automatic cycles</td></tr>
<tr><td><b>Green</b> illuminated button</td><td>Set to cycle start conditions</td></tr>
<tr><td><b>Blue</b> illuminated button</td><td>Cycle start</td></tr>
<tr><td><b>Manual +</b> / <b>manual −</b> buttons</td><td>With the move chosen on screen: manual moves</td></tr>
<tr><td><b>Red</b> latching emergency stop</td><td>—</td></tr>
</table>
"""),

    ("mtc8086-method", "Method and conventions", r"""
<h3>1) Approach</h3>
<ol>
<li><b>Specification</b>, then <b>analysis</b>: list of inputs / outputs, hardware, <b>grafcets</b> (and algorithms for
the PL/M routines).</li>
<li><b>Declarations</b> from the reservation grids (registers, flags, SA…).</li>
<li><b>Program</b>: the combinational part (faults, manual commands, initialisation, cycle start conditions), then the
sequential part, a direct translation of the grafcets.</li>
</ol>
<h3>2) Variable names</h3>
""" + _TABLE + r"""
<tr><th>Inputs</th><th>Outputs</th></tr>
<tr><td><code>SQ</code> sensor (part present, limit switch) · <code>SB</code> push-button · <code>SA:n</code> multi-position
selector · <code>SM:n</code> manual operation switch · <code>SK</code> relay contact · <code>SP</code> pressure switch ·
<code>SL</code> level</td>
<td><code>KA</code> auxiliary relay · <code>KM</code> power relay · <code>KL</code> latching relay · <code>YV</code> solenoid
valve · <code>YA</code> / <code>YB</code> / <code>YC</code> / <code>YH</code> electromagnet, brake, clutch, chuck ·
<code>HL</code> lamp</td></tr>
</table>
<p>When one MTC drives several independent machines, each machine is a <b>module</b> and a letter marks it in the names
(<code>SQA1</code>, <code>YVB3</code>…). Declaration comment: for a sensor, <b>what actuates it</b>; for an actuator,
<b>what it causes</b>.</p>
<h3>3) Recommendations</h3>
<ul>
<li><b>One group of statements per step</b>: the step alone with its title, its actions, then the conditions to the next steps. Do not
chain “sub-sequences” inside one step.</li>
<li><b>Sequential rather than combinational</b> when there is a choice; keep equations in <b>canonical form</b> (do not
“reduce” them with De Morgan at the expense of readability); few parentheses (one level).</li>
<li><b>L flags</b>: to pass a sequence state to another, remember an event or exchange with a routine. Do not set a flag
with another flag as a condition, nor use one to save conditions. Comment where it comes from wherever it is tested.</li>
<li><b>Do not test a flag in the step where it is set or reset</b> (except LP, LQ, LV, LT, LR): the FIFO queue would give
confusing results.</li>
<li><b>Link two sequences</b> through the other's step (<code>2T4 &amp; 1T4</code>) or, better, through a flag set in the
triggering step: the sequence stays reusable. Put the reference in a comment on both sides (<code>L150 ⇥ ref 2T5</code>).</li>
<li><b>Main and secondary sequences</b> clearly separated (on a grinder, dressing 5T depends on the automatic cycle 1T).
A sequence can act as a <b>subroutine</b>: the caller waits for it at its step 0 (<code>4T1 &amp; 5T0 → 4T2</code> then
<code>4T2 &amp; 5T0 → 4T3</code>).</li>
</ul>
<h3>4) Wiring identification</h3>
""" + _TABLE + r"""
<tr><th>Item</th><th>Mark</th><th>Example</th></tr>
<tr><td>Cabinet (interface, power…)</td><td>N + module + number</td><td>NC50</td></tr>
<tr><td>Junction box</td><td>XT + module + number</td><td>XTC1</td></tr>
<tr><td>Motor</td><td>M + module + number</td><td>—</td></tr>
<tr><td>Cable</td><td>W + module + number</td><td>WC62</td></tr>
</table>
<p>Inputs / outputs, keyboards and screens are connected through <b>plugs</b> when the controller is not attached to the
machine (all the more when one controller drives several machines). See also <a href="#mtc-style">Writing a
maintainable MTC program</a>.</p>
"""),
]
