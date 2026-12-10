"""
Aide de la compilation sans DOSBox (1.8.0) : cinq pages, du plus simple au plus technique.

La première page suffit pour compiler ; les liens du texte mènent aux pages détaillées (procédure, commandes,
environnement, résultat et dépannage). Les repères <!--img:nom--> placent les captures d'écran recadrées
(help_images/<langue>/<nom>.png, créées par make_help_images.py) ; une capture absente est simplement ignorée.
"""

_NOTE = '<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#EEF5E9"><tr><td>{}</td></tr></table>'
_WARN = '<table width="100%" cellpadding="6" cellspacing="0" bgcolor="#FFF4CE"><tr><td>{}</td></tr></table>'
_TABLE = '<table border="1" cellspacing="0" cellpadding="4" width="100%">'

COMPILE_FR = [
    ("compile", "Compiler un programme", r"""
<p><b>Outils &gt; Compiler…</b> (<b>Ctrl+F9</b>) produit le fichier
<b>.HEX</b> à graver dans l'EPROM, <b>sans DOSBox</b>. Les compilateurs d'origine de V30_root (MCO80, MCO86, MCO.EXE,
OH80, OH86…) sont exécutés tels quels par un émulateur intégré : le .HEX obtenu est <b>identique, octet par octet</b>,
à celui produit sous DOSBox.</p>
<!--img:compile_menu-->
<h3>1) En bref : quatre étapes</h3>
<ol>
<li>Ouvrez le programme .MTC et <b>enregistrez</b> vos modifications : le compilateur lit le fichier du disque.</li>
<li>Lancez <b>Outils &gt; Compiler…</b> (Ctrl+F9).</li>
<li>Vérifiez le haut de la fenêtre : <b>dossier V30_root</b>, <b>série</b> et <b>procédure</b>. Dans la plupart des cas tout
est déjà rempli et la procédure proposée est le <b>script du dossier</b> (GENxxx.CSD, GENxxx.BAT, COMPILE.BAT),
c'est-à-dire exactement ce que l'on lançait dans DOSBox.<br>
<b>Exception :</b> si le programme ouvert n'est pas celui que compile le script (archive
<code>MTC515_020926.000.MTC</code> ouverte, script qui compile <code>MTC515.MTC</code>), la <b>Compilation standard</b> du
programme ouvert est sélectionnée et le bandeau le signale. Le nom de l'archive étant trop long pour les outils DOS, elle
est compilée sous un nom provisoire, puis les fichiers produits reprennent son nom (<code>MTC515_020926.000.HEX</code>) :
le <code>MTC515.HEX</code> du programme en service n'est pas modifié.</li>
<li>Cliquez sur <b>Compiler</b>. Un bandeau <span style="color:#155724"><b>vert</b></span> indique le ou les .HEX produits
dans le dossier du programme ; un bandeau <span style="color:#721C24"><b>rouge</b></span> signale un problème.</li>
<li>Sous le bandeau vert, la ligne <b>EPROM à utiliser</b> rappelle les EPROM à programmer, l'adresse de début à saisir
dans le programmateur et le remplissage. <b>Exemple :</b> « EPROM à utiliser : 2 × 27C010 (paire et impaire) · début
80000H · 133 Ko / 256 Ko (52 %) ». Pour un MTC90 : pas d'EPROM, le programme est injecté par câble. Si le code ne tient
pas, le bandeau passe au rouge.</li>
</ol>
<p><b>Historique…</b> : les 10 dernières compilations réussies sur ce poste, tous programmes confondus : date, programme,
automate et EPROM à utiliser. Le survol d'une ligne affiche le chemin du programme et le nom du .HEX.</p>
<!--img:compile-->
<h3>2) La fenêtre en un coup d'œil</h3>
""" + _TABLE + r"""
<tr><th>Zone</th><th>Rôle</th><th>Pour en savoir plus</th></tr>
<tr><td><b>Programme</b> : fichier, dossier V30_root, série</td><td>Quel programme, avec quels compilateurs</td>
<td>ci-dessous</td></tr>
<tr><td><b>Procédure</b></td><td>Script du dossier, compilation standard ou commandes personnalisées</td>
<td><a href="#compile-proc">Choisir la procédure</a></td></tr>
<tr><td><b>Commandes exécutées</b></td><td>Les lignes réellement lancées, modifiables avant le lancement</td>
<td><a href="#compile-cmd">Commandes : lire, modifier, personnaliser</a></td></tr>
<tr><td><b>Environnement</b></td><td>RTCS/UDI (anciens outils Intel) ou DOS</td>
<td><a href="#compile-env">Environnement RTCS/UDI ou DOS</a></td></tr>
<tr><td><b>Bandeau, journal, erreurs</b></td><td>Résultat, messages des compilateurs, accès aux lignes en erreur</td>
<td><a href="#compile-result">Résultat, erreurs et dépannage</a></td></tr>
<tr><td><b>MTC90</b></td><td>Envoi du .HEX dans l'automate par le câble série USB</td>
<td><a href="#compile-inject">Injecter dans un MTC90</a></td></tr>
</table>
<h3>3) Dossier V30_root et série</h3>
<!--img:compile_target-->
<ul>
<li><b>Dossier V30_root</b> : le dossier qui contient <code>UDI.EXE</code> et les sous-dossiers <code>MTC80</code>,
<code>MTC86</code>, <code>MTC90</code>. Il est trouvé automatiquement quand le programme est rangé dans
<code>…\V30_root\MTCxx\APPLI\…</code> ; sinon, choisissez-le une fois (bouton <b>Parcourir…</b> ou
<b>Outils &gt; Dossier V30_root des compilateurs…</b>) : il est mémorisé.</li>
<li><b>Série d'automate</b> (80, 86, 90) : déduite du chemin du programme. Elle détermine la compilation standard et le
fichier ATTACH utilisé ; changez-la seulement si le programme est rangé hors de V30_root.</li>
<li>Le programme peut se trouver <b>hors de V30_root</b>, par exemple dans votre dossier de travail sur le PC ou sur une
clé USB : son dossier est alors placé virtuellement dans <code>V30_root\MTCxx\APPLI</code>, si bien que les chemins des
scripts (<code>..\..\UTIL</code>, <code>..\..\EXC</code>) restent valables. Le .HEX et les listings sont écrits dans le
dossier du programme.</li>
<li><b>Programme sur le réseau</b> (J:, <code>\\serveur\…</code>) : <b>Compiler</b> n'est pas proposé, car les dossiers du
réseau ne sont jamais modifiés. Copiez le dossier du programme dans votre dossier de travail, ouvrez-le depuis là, puis
compilez.</li>
<li>Les anciens scripts copient parfois les outils depuis un dossier <code>UTIL</code> qui n'existe plus
(<code>..\UTIL</code>, <code>..\..\..\UTIL</code>, <code>C:\V30_ROOT\MTC80\UTIL</code>…). Dans ce cas les outils sont pris
dans <code>C:\V30_ROOT\UTIL</code> et le journal l'indique (« dossier absent : … pris dans … ») ; le script n'est pas
modifié.</li>
</ul>
<h3>4) Bon à savoir</h3>
<ul>
<li>La fenêtre n'est pas bloquante : corrigez le code, enregistrez, puis cliquez de nouveau sur <b>Compiler</b>.
<b>Arrêter</b> interrompt une compilation en cours.</li>
<li>Les fichiers produits (.OBJ, .HEX, .LST…) sont écrits dans le dossier du programme, comme sous DOSBox ;
<b>Ouvrir le dossier</b> l'affiche dans l'explorateur.</li>
<li>Deux compilations successives donnent le même .HEX ; seules la date et l'heure de compilation inscrites dans
certains fichiers changent (comme entre deux compilations DOSBox).</li>
<li>La procédure choisie et la série sont mémorisées <b>pour chaque dossier de programme</b>.</li>
</ul>
"""),

    ("compile-proc", "Choisir la procédure", r"""
<p>La liste <b>Procédure</b> propose, dans cet ordre : les <b>scripts du dossier</b> du programme, la <b>compilation
standard</b> de la série, puis les <b>commandes personnalisées</b>. Le choix remplit la zone
<a href="#compile-cmd">Commandes exécutées</a> et règle l'<a href="#compile-env">environnement</a>.</p>
<!--img:compile_proc-->
<h3>1) Script du dossier (recommandé)</h3>
<p>Tous les fichiers <code>.CSD</code> (scripts RTCS/UDI) et <code>.BAT</code> (scripts DOS) du dossier du programme sont
proposés, ceux qui commencent par <code>GEN</code> en premier. Le script est exécuté <b>tel quel</b>, comme dans DOSBox :
la commande affichée est <code>SUBMIT GENxxx</code> pour un .CSD, le nom du fichier pour un .BAT.
Le bouton <b>Voir le script</b> affiche son contenu sans quitter la fenêtre.</p>
<!--img:compile_script-->
""" + _TABLE + r"""
<tr><th>Exemple</th><th>Série</th><th>Ce que fait le script</th></tr>
<tr><td><code>GEN125.CSD</code></td><td>80</td><td>MCO80 MTC125.MTC MEX054, puis OH80 → MTC125.HEX</td></tr>
<tr><td><code>GEN377.CSD</code></td><td>86</td><td>MCO86 avec option SCO, OH86, puis nettoyage (DEL *.MP*, *.GRF…)</td></tr>
<tr><td><code>GEN352.CSD</code></td><td>86</td><td>Option graphique : PLM86, LINK86, GENTAB, MCO86, OH86 → MTC352.HEX
<b>et</b> GEM352.HEX</td></tr>
<tr><td><code>GEN459.BAT</code></td><td>86 récente</td><td>MCO.EXE (DOS) puis OH86.EXE</td></tr>
<tr><td><code>COMPILE.BAT</code></td><td>90</td><td>MCO.EXE, LINK86, OH86.EXE, puis effacement des fichiers de travail</td></tr>
</table>
""" + _WARN.format(r"""<b>Attention :</b> les commandes <code>DEL</code> d'un script suppriment réellement les fichiers,
comme sous DOSBox. Par exemple <code>GEN377.CSD</code> efface les fichiers <code>.GRF</code> du dossier : faites une copie de
ce que vous voulez garder, ou utilisez la compilation standard.""") + r"""
<h3>2) Compilation standard</h3>
<p>Construite automatiquement à partir de la série, quand le dossier n'a pas de script ou pour vérifier une compilation
simple :</p>
""" + _TABLE + r"""
<tr><th>Série</th><th>Commandes proposées</th><th>Environnement</th></tr>
<tr><td>80</td><td><code>MCO80 &lt;programme&gt;.MTC &lt;exec&gt;</code><br><code>OH80 &lt;programme&gt;.OBJ</code></td><td>RTCS/UDI</td></tr>
<tr><td>86</td><td><code>MCO86 &lt;programme&gt;.MTC &lt;table&gt;</code><br><code>OH86 &lt;programme&gt;.OBJ</code></td><td>RTCS/UDI</td></tr>
<tr><td>86 avec MCO.EXE dans le dossier, 90</td><td><code>MCO &lt;programme&gt;.MTC &lt;table&gt;</code><br><code>OH86 &lt;programme&gt;.OBJ</code></td><td>DOS</td></tr>
</table>
<p>La <b>table</b> (fichier <code>.TAB</code> de l'exec) est prise dans le dossier du programme, sinon dans
<code>MTCxx\EXC</code>. <b>Vérifiez-la toujours</b> : c'est elle qui correspond à l'exec de l'automate. La compilation
standard ne fait ni l'option graphique (GEMxxx.HEX), ni les options particulières (<code>SCO(…)</code>) : pour ces
programmes, gardez le script du dossier. Le détail de la syntaxe est dans
<a href="#compile-cmd">Commandes : lire, modifier, personnaliser</a>.</p>
<h3>3) Commandes personnalisées</h3>
<p>Une zone libre pour écrire vos propres commandes. Elles sont <b>mémorisées pour ce dossier</b> avec leur
environnement et reviennent à la prochaine ouverture. Voir
<a href="#compile-cmd">Créer des commandes personnalisées</a>.</p>
<h3>4) Quelle procédure choisir ?</h3>
""" + _TABLE + r"""
<tr><th>Situation</th><th>Procédure</th></tr>
<tr><td>Le dossier contient un GENxxx.CSD, GENxxx.BAT ou COMPILE.BAT</td><td>Le script (cas normal)</td></tr>
<tr><td>Aucun script dans le dossier</td><td>Compilation standard, en vérifiant la table</td></tr>
<tr><td>Le script lance un outil absent ou efface des fichiers à garder</td><td>Commandes personnalisées (en recopiant
les lignes utiles du script)</td></tr>
<tr><td>Essai ponctuel (autre table, option…)</td><td>Modifier les commandes affichées : la modification ne vaut que
pour ce lancement</td></tr>
</table>
<p>La procédure utilisée au dernier clic sur <b>Compiler</b> est reproposée à la prochaine ouverture, pour ce dossier.</p>
"""),

    ("compile-cmd", "Commandes : lire, modifier, personnaliser", r"""
<p>La zone <b>Commandes exécutées</b> montre, <b>avant le lancement</b>, les lignes qui seront exécutées dans le dossier du
programme : une commande par ligne, dans l'ordre, dans l'<a href="#compile-env">environnement</a> choisi juste au-dessus.
Le texte gris sous la zone rappelle d'où viennent les commandes.</p>
<!--img:compile_cmds-->
<h3>1) Modifier ponctuellement</h3>
<p>Les commandes d'un script ou de la compilation standard peuvent être modifiées avant de cliquer sur <b>Compiler</b>
(autre table, option ajoutée…). La modification ne vaut <b>que pour ce lancement</b> : le fichier script n'est jamais
modifié et les commandes d'origine reviennent dès que l'on change de procédure ou que l'on rouvre la fenêtre.
Pour garder des commandes, utilisez les commandes personnalisées.</p>
<h3>2) Créer des commandes personnalisées</h3>
<ol>
<li>Dans <b>Procédure</b>, choisissez la compilation standard (ou le script) et <b>copiez</b> ses commandes : c'est le
meilleur point de départ.</li>
<li>Choisissez <b>Commandes personnalisées</b>, collez puis adaptez les lignes.</li>
<li>Réglez l'<b>environnement</b> : RTCS/UDI pour MCO80 / MCO86, DOS pour MCO.EXE et les .BAT
(voir <a href="#compile-env">Environnement RTCS/UDI ou DOS</a>).</li>
<li>Cliquez sur <b>Compiler</b>. Les commandes et l'environnement sont mémorisés pour ce dossier.</li>
</ol>
<!--img:compile_custom-->
<h3>3) Syntaxe des compilateurs</h3>
""" + _TABLE + r"""
<tr><th>Série</th><th>Compilation</th><th>Conversion en .HEX</th></tr>
<tr><td>80 (UDI)</td><td><code>MCO80 MTC125.MTC MEX054</code><br>le 2<sup>e</sup> paramètre est l'exec, sans extension :
le fichier <code>MEX054.TAB</code> doit être présent</td><td><code>OH80 MTC125.OBJ</code></td></tr>
<tr><td>86 (UDI)</td><td><code>MCO86 MTC377.MTC MEX86033</code><br>option possible : <code>SCO(894886.SCO)</code>
à la fin de la ligne</td><td><code>OH86 MTC377.OBJ</code></td></tr>
<tr><td>86 récente, 90 (DOS)</td><td><code>MCO MTC459.MTC M512_014</code><br>autre forme, extraite du COMPILE.BAT du MTC499 :
<code>MCO 499.TMP MTC90.TAB</code></td><td><code>OH86 MTC459.OBJ</code></td></tr>
</table>
<p>Le compilateur produit le <code>.OBJ</code> (et souvent un <code>.LST</code>) ; le convertisseur OH80 / OH86 en tire le
<code>.HEX</code> à graver. Sous UDI, une table de <code>MTCxx\EXC</code> s'écrit <code>:EXC:MEX86033</code>.</p>
<h3>4) Option graphique (GEMxxx.HEX)</h3>
<p>Les programmes avec option graphique produisent un second fichier, <code>GEMxxx.HEX</code>, par une chaîne plus longue.
Exemple de <code>GEN352.CSD</code> :</p>
<pre>PLM86 VIS352.P86
link86 vis352.obj, &amp;
:sys:mtcutil.lib to gem352.obj map print (gem352.mpo)
submit :sys:ex_v05(gem352.obj,gem352)
..\..\UTIL\GENTAB XGEM352.USR ..\..\EXC\EXCV05.86,gem352.86 xgem352.tab
MCO86 MTC352.MTC XGEM352
OH86 MTC352.OBJ
OH86 GEM352.86</pre>
<p>Pour ces programmes, utilisez le script du dossier plutôt que des commandes réécrites. Créer ou modifier les écrans : <a href="#compile-gem">Option graphique (GEM)</a>.</p>
<h3>5) Commandes reconnues</h3>
<ul>
<li><b>Programmes</b> : sous DOS, tout <code>.EXE</code>, <code>.COM</code> ou <code>.BAT</code> trouvé dans le dossier du
programme puis dans le PATH (<code>C:\BAT ; C:\V30_ROOT ; C:\V30_ROOT\UTIL</code>) ; sous RTCS/UDI, les outils Intel
du dossier <code>MTCxx\UTIL</code> (MCO80, MCO86, OH80, OH86, PLM86, LINK86, LOC86…).</li>
<li><b>Commandes DOS internes</b> : <code>DEL</code> / <code>ERASE</code>, <code>COPY</code>, <code>REN</code>,
<code>TYPE</code>, <code>ECHO</code>, <code>CD</code>, <code>MD</code>, <code>SET</code>, <code>PATH</code>,
<code>CALL</code>, <code>REM</code>.</li>
<li><b>Sans effet</b> (la compilation est automatique) : <code>PAUSE</code> (pas d'attente de touche), <code>CLS</code>,
<code>TIME</code>, <code>DATE</code>, <code>VER</code>, <code>GOTO</code>, <code>IF</code>, <code>FOR</code>,
<code>SHIFT</code>, <code>CHOICE</code>.</li>
<li><b>Sous RTCS/UDI</b> : <code>SUBMIT nom</code> ou <code>SUBMIT nom(param1,param2)</code> lance un autre script .CSD ;
une ligne terminée par <code>&amp;</code> continue sur la ligne suivante.</li>
</ul>
""" + _NOTE.format(r"""<b>Pour aller plus loin</b><br>
• Les commandes s'enchaînent même si l'une échoue (comme un .BAT sans test) : lisez le journal depuis la
<b>première</b> erreur.<br>
• Les noms de fichiers suivent la règle DOS 8.3 : un nom long est vu tronqué (<code>DECGEN_RMX.LIT</code> devient
<code>DECGEN_R.LIT</code>). Il en va de même pour les dossiers, espaces supprimés (<code>MTC515 - Copie</code> devient
<code>MTC515-C</code>).<br>
• Les chemins relatifs des scripts (<code>..\..\UTIL</code>, <code>..\..\EXC</code>) sont valables, y compris pour un
programme rangé hors de V30_root.<br>
• Un outil absent de V30_root (par exemple <code>MAJ255</code> appelé par certains COMPILE.BAT) est signalé
« Commande ou nom de fichier incorrect » et la suite continue.""") + r"""
"""),

    ("compile-gem", "Option graphique (GEM)", r"""
<p>Le <b>GEM</b> est l'option graphique du MTC série 86 : les écrans affichés sur le terminal vidéo de la machine
(menus, valeurs, saisies de l'opérateur). Il est écrit à part du programme MTC, en langage <b>PL/M-86</b>, et produit un
second fichier à graver, <code>GEMxxx.HEX</code>. Cette page s'appuie sur le programme <b>MTC352</b> et sur les fichiers
de définitions de <code>MTC86\SYS</code> (<code>PRCGEM_R.LIT</code>, <code>VIDRGB_R.LIT</code>).</p>
<h3>1) Les fichiers d'un GEM</h3>
""" + _TABLE + r"""
<tr><th>Fichier (dossier du programme)</th><th>Rôle</th></tr>
<tr><td><code>VISxxx.P86</code></td><td><b>Source des écrans</b> (PL/M-86) : le seul fichier que l'on écrit vraiment</td></tr>
<tr><td><code>XGEMxxx.USR</code></td><td>Liste des routines « calli / calla » à connaître du compilateur MTC (MTC352 :
<code>SMTCL</code> ; MTC317 : <code>CVDA</code>, routine PUBLIC de <code>CVDA.P86</code>)</td></tr>
<tr><td><code>GENxxx.CSD</code></td><td>Script de compilation complet (voir ci-dessous)</td></tr>
<tr><td><code>GEMxxx.HEX</code>, <code>MTCxxx.HEX</code></td><td>Les deux fichiers produits, à graver</td></tr>
</table>
<h3>2) La chaîne de compilation</h3>
""" + _TABLE + r"""
<tr><th>Commande de GEN352.CSD</th><th>Résultat</th></tr>
<tr><td><code>PLM86 VIS352.P86</code></td><td>Compile les écrans → <code>VIS352.OBJ</code></td></tr>
<tr><td><code>link86 vis352.obj, :sys:mtcutil.lib …</code></td><td>Ajoute la bibliothèque MTC → <code>GEM352.OBJ</code></td></tr>
<tr><td><code>submit :sys:ex_v05(gem352.obj,gem352)</code></td><td>Liaison avec l'exec EXCV05 et placement en mémoire
(code en D5000h) → <code>GEM352.86</code></td></tr>
<tr><td><code>GENTAB XGEM352.USR …EXCV05.86,gem352.86 xgem352.tab</code></td><td>Table d'exec propre au GEM →
<code>XGEM352.TAB</code></td></tr>
<tr><td><code>MCO86 MTC352.MTC XGEM352</code></td><td>Compile le programme MTC <b>avec cette table</b></td></tr>
<tr><td><code>OH86 MTC352.OBJ</code> / <code>OH86 GEM352.86</code></td><td><code>MTC352.HEX</code> et <code>GEM352.HEX</code></td></tr>
</table>
<p>Le programme MTC est compilé avec la table <code>XGEMxxx</code> issue du GEM : les deux .HEX vont ensemble. Après toute
modification du GEM, recompilez les deux (le script le fait).</p>
<h3>3) Écrire un écran</h3>
<p>L'écran fait <b>80 colonnes × 25 lignes</b>. Chaque écran est un <b>arbre</b> : une liste d'objets de la forme</p>
<pre>X, Y, COULEUR, COULEUR_2, FLAG, TYPE, @OBJET</pre>
<ul>
<li><b>X, Y</b> : colonne (0-79) et ligne (0-24).</li>
<li><b>COULEUR</b> : fond + texte, par exemple <code>BCK$BLK+FOR$GRN</code> (vert sur noir). Couleurs : BLK, BLU, GRN, RED,
BGR, VIO, AMB, WHI ; <code>FOR$FLK</code> fait clignoter.</li>
<li><b>FLAG</b> : <code>@LF(380)</code> lie l'objet au flag <b>L380</b> du programme ; dans MTC352, l'objet prend la
première couleur quand le flag vaut 0 et la seconde quand il vaut 1 (des flèches noires sur noir, donc invisibles,
deviennent vertes). Sans lien : <code>@Nul$Tree</code>.</li>
<li><b>TYPE</b> : voir le tableau ci-dessous.</li>
</ul>
""" + _TABLE + r"""
<tr><th>Type</th><th>Effet</th><th>Exemple (MTC352)</th></tr>
<tr><td><code>TYP$TEXT</code></td><td>Texte fixe</td><td>titre de l'écran</td></tr>
<tr><td><code>TYP$RMTC+ASC$LEN$6+TYP$UPDT</code></td><td>Affiche un registre sur 6 caractères, rafraîchi en
permanence</td><td><code>@REG(333)</code> = R333</td></tr>
<tr><td><code>TYP$RMTC+ASC$LEN$6+TYP$EDIT</code></td><td>Valeur <b>saisissable</b> par l'opérateur</td><td>présélection
R332</td></tr>
<tr><td><code>TYP$TEXT+TYP$ENTR</code> suivi de <code>TYP$STRU+TYP$IACT</code></td><td>Choix validé par l'opérateur, qui
lance une routine</td><td>« ALIM RECTIF SANS DECOMPTAGE » → <code>CHOIX1</code></td></tr>
<tr><td><code>TYP$STRU+TYP$MENV</code></td><td>Menu vertical : liste « texte → écran », terminée par
<code>@Nul$Tree</code></td><td>menu principal</td></tr>
<tr><td><code>TYP$STRU+TYP$GBOX</code></td><td>Cadre / effacement de la zone</td><td>première ligne de chaque arbre</td></tr>
<tr><td><code>+TYP$LAST</code></td><td><b>Obligatoire</b> sur le dernier objet de l'arbre</td><td></td></tr>
</table>
<p>Un texte est déclaré avec sa longueur en tête : <code>DEC TEXTIM(*) BYTE DATA (25,'FLEXS IR : MENU PRINCIPAL');</code>
— le nombre doit être égal au nombre de caractères. L'écran d'accueil est désigné par la ligne
<code>DEC INIT$GEM$TREE POINTER AT (0DFFFCH) DATA(@GEM$Tree);</code>, à conserver.</p>
<h3>4) Agir sur le programme MTC : les routines</h3>
<pre>CHOIX1:PROCEDURE PUBLIC;
    IF NOT(LF(363)) THEN DO;
        CALL SMTCL(381,000H);    /* L381 = 0 */
        CALL SMTCL(380,0FFH);    /* L380 = 1 */
    END;
END CHOIX1;</pre>
<ul>
<li><code>REG(n)</code> est le registre <b>Rn</b>, <code>LF(n)</code> le flag <b>Ln</b>.</li>
<li>Un registre s'écrit directement : <code>REG(331)=0;</code>.</li>
<li>Un flag se commande par <code>CALL SMTCL(n, 0FFH)</code> (à 1) ou <code>CALL SMTCL(n, 000H)</code> (à 0).</li>
<li>Dans le programme MTC, <b>déclarez et utilisez</b> les R et L affichés ou commandés par les écrans, comme toute autre
variable.</li>
</ul>
<h3>5) Créer le GEM d'un nouveau programme</h3>
<ol>
<li>Copiez <code>VIS352.P86</code>, <code>XGEM352.USR</code> et <code>GEN352.CSD</code> dans le dossier du programme en
remplaçant <b>352</b> par le numéro du projet dans les noms.</li>
<li>Dans <code>GENxxx.CSD</code>, remplacez aussi 352 dans <b>toutes</b> les lignes (VIS, GEM, XGEM, MTC).</li>
<li>Dans <code>VISxxx.P86</code>, renommez le module (<code>VISxxx$MODULE:DO;</code> … <code>END VISxxx$MODULE;</code>) et
écrivez vos écrans à partir des arbres existants, dans l'<a href="#compile-p86">éditeur PL/M</a> : l'aperçu montre
l'écran au fur et à mesure et le bandeau Problèmes signale les erreurs courantes.</li>
<li>Ouvrez le programme .MTC, <a href="#compile">Compilation &gt; Compiler…</a>, procédure <b>Script GENxxx.CSD</b> : le
bandeau vert doit citer <b>mtcxxx.hex et gemxxx.hex</b>.</li>
<li>Gravez les deux fichiers .HEX sur les EPROM prévues pour chacun.</li>
</ol>
""" + _WARN.format(r"""<b>Pièges fréquents :</b> un arbre sans <code>TYP$LAST</code> sur son dernier objet ; une longueur de texte
qui ne correspond pas au nombre de caractères ; une ligne de <code>GENxxx.CSD</code> qui porte encore l'ancien numéro ;
oublier de regraver <code>MTCxxx.HEX</code> après une modification du GEM. Les avertissements de LINK86 (WARNING 12, 26,
38, 66) apparaissent aussi sur MTC352 et n'empêchent pas la production des .HEX.""") + r"""
"""),
    ("compile-p86", "Éditeur PL/M (.P86) et aperçu des écrans", r"""
<p>Les sources PL/M-86 (<code>.P86</code> : écrans GEM, routines appelées par le programme MTC) s'ouvrent dans un
<b>éditeur séparé</b>, une fenêtre par fichier :</p>
<ul>
<li><b>Outils &gt; Ouvrir un fichier PL/M (.P86)…</b>, ou <b>Outils &gt; Fichiers PL/M du programme</b> ;</li>
<li>le bouton <b>GEM</b> de la barre d'outils, visible quand le dossier du programme contient des .P86 : il ouvre
directement la fenêtre (les autres .P86 sont listés à gauche) ;</li>
<li>ou en glissant un fichier .P86 sur MTC Notepad.</li>
</ul>
<p>La fenêtre comprend : <b>à gauche</b>, l'espace de travail avec les <b>fichiers du GEM</b> (tous les .P86 du dossier, avec
leur nombre d'écrans et de routines ; un clic ouvre le fichier dans la même fenêtre) et, en dessous, le <b>plan</b> du
fichier ouvert ; <b>au centre</b> le code ; <b>à droite</b> l'aperçu de l'écran ; <b>en bas</b>, le bandeau des
<b>problèmes</b>.</p>
<!--img:p86_window-->
<h3>1) Le texte</h3>
<ul>
<li>Coloration dans l'esprit des fichiers MTC : commentaires <code>/* … */</code> en vert, textes <code>'…'</code> en rouge
sombre, mots du langage en bleu gras, constantes GEM (<code>TYP$…</code>, <code>BCK$…</code>, <code>FOR$…</code>) en
violet, variables du programme (<code>REG</code>, <code>LF</code>, <code>SMTCL</code>) en bleu marine, routines en
orange.</li>
<li>Lecture seule tant que le <b>mode Édition</b> (Ctrl+E) n'est pas activé ; <b>Ctrl+S</b> enregistre (une copie
<code>.P86.bak</code> de l'original est faite au premier enregistrement ; encodage et fins de ligne DOS conservés).</li>
<li><b>Infobulles</b> : une constante GEM est décodée (« TYP$EDIT = 4000H : saisissable par l'opérateur ») ;
<code>REG(332)</code> devient <b>R332</b> avec le commentaire de sa déclaration dans le programme MTC ; une ligne d'objet
d'écran est décrite (« registre R332, 6 caractères, saisissable, (63, 13) »).</li>
<li><b>Ctrl+clic</b> sur une routine ou une déclaration : y aller ; <b>Ctrl+F</b> : rechercher.</li>
</ul>
<h3>2) L'aperçu des écrans</h3>
<!--img:p86_preview-->
<ul>
<li>Chaque arbre GEM est dessiné en <b>80 × 25</b>, avec ses couleurs ; les champs saisissables sont soulignés.</li>
<li>Un <b>clic</b> sur un élément amène à sa ligne dans le code ; inversement, la ligne du curseur est encadrée en jaune
dans l'aperçu. <b>Zones</b> montre le contour de tous les éléments.</li>
<li><b>Menus vers</b> : boutons pour suivre les entrées de menu, comme sur la machine ; <b>Accueil</b> revient à
l'écran de départ.</li>
<li><b>Flags à 1</b> : cochez un flag (L380…) pour voir l'écran quand il vaut 1 (par exemple les flèches qui
apparaissent devant le choix sélectionné).</li>
<li><b>Pupitres</b> (écrans générés, par exemple PUP409 / PUB409 de la FSF 150) : les voyants d'entrées et de sorties
sont dessinés ; un <b>clic</b> sur un voyant le fait passer d'éteint (rouge) à allumé (jaune). Le premier choix de
l'opérateur est en vidéo inverse, comme sous le curseur de la machine ; un clic sur un autre choix l'y place.</li>
<li><b>GEM en plusieurs fichiers</b> : les autres .P86 du dossier sont lus en même temps (ils sont liés ensemble par
LINK86) ; un lien vers un écran défini dans un autre fichier ouvre ce fichier dans la même fenêtre.</li>
<li>L'aperçu est une <b>estimation</b> construite à partir de la source : valeurs à 0, une ligne par entrée de menu, couleurs calées sur des photos d'écrans réels. Il ne
remplace pas un essai sur la machine.</li>
</ul>
<h3>3) Plan et problèmes</h3>
<ul>
<li><b>Plan</b> : écrans (arbres), routines, textes, variables du programme MTC utilisées (affichée, saisie, change une
couleur, lue, écrite), inclusions.</li>
<li><b>Problèmes</b> : longueur annoncée d'un texte différente du texte écrit, <code>TYP$LAST</code> manquant, position hors
de l'écran ou débordant à droite, nombre d'objets différent de la déclaration, nom <code>@…</code> inconnu, indice hors
des tableaux de l'exec, et <b>R / L utilisés par le .P86 mais absents du programme MTC</b> du dossier. Double-clic : aller
à la ligne.</li>
</ul>
<h3>4) Liens avec le programme MTC</h3>
<ul>
<li>Dans l'éditeur MTC, l'infobulle d'une variable indique aussi l'écran ou la routine PL/M qui l'utilise.</li>
<li>Une variable seulement affichée ou commandée par un écran n'est plus signalée « déclarée mais jamais utilisée ».</li>
<li><b>Programme MTC</b> ouvre le .MTC du dossier ; <b>Compiler</b> (Ctrl+F9) ouvre la fenêtre de
<a href="#compile">compilation</a> de ce programme (le script GENxxx.CSD recompile écrans et programme). Voir aussi
<a href="#compile-gem">Option graphique (GEM)</a>.</li>
</ul>
"""),
    ("compile-env", "Environnement RTCS/UDI ou DOS", r"""
<p>Les compilateurs MTC appartiennent à deux familles qui ne s'exécutent pas de la même façon. Le réglage
<b>Environnement</b> indique comment interpréter les <a href="#compile-cmd">commandes</a>. Il est réglé automatiquement par
la procédure : on ne le change que pour des commandes personnalisées.</p>
<!--img:compile_env-->
<h3>1) RTCS/UDI : les outils Intel (séries 80 et 86)</h3>
<p>MCO80, MCO86, OH80, OH86, PLM86, LINK86, LOC86 sont des programmes Intel (iRMX) qui tournent sous
<b>RTCS/UDI</b> (<code>UDI.EXE</code>, à la racine de V30_root). Leurs scripts sont les fichiers <code>.CSD</code>.
Avant vos commandes, le contenu de <code>ATTACH80.CSD</code> (série 80) ou <code>ATTACH86.CSD</code> (séries 86 et 90)
est exécuté automatiquement :</p>
<ul>
<li><code>prefix=</code> : dossier où UDI cherche les outils (<code>MTCxx\UTIL</code>) ;</li>
<li><code>attach</code> : noms logiques utilisables dans les commandes, par exemple <code>:EXC:</code> (tables d'exec),
<code>:SYS:</code> (bibliothèques et scripts système), <code>:USR:</code>, <code>:UTIL:</code>, <code>:LANG:</code>.</li>
</ul>
<p>Dans le journal, les outils UDI s'annoncent par « RTCS/UDI V5.5 ».</p>
<h3>2) DOS : MCO.EXE et les fichiers .BAT (série 86 récente, série 90)</h3>
<p>MCO.EXE, OH86.EXE, LINK86.EXE, GENTAB.EXE sont des programmes MS-DOS ; leurs scripts sont les fichiers
<code>.BAT</code>. Les programmes sont cherchés dans le dossier du programme, puis dans le PATH
(<code>C:\BAT ; C:\V30_ROOT ; C:\V30_ROOT\UTIL</code>).</p>
<h3>3) Comment choisir ?</h3>
""" + _TABLE + r"""
<tr><th>Les commandes contiennent…</th><th>Environnement</th></tr>
<tr><td><code>SUBMIT</code>, un fichier <code>.CSD</code>, <code>MCO80</code>, <code>MCO86</code>, <code>PLM86</code>,
des noms logiques <code>:EXC:</code>, <code>:SYS:</code></td><td>RTCS/UDI</td></tr>
<tr><td>un fichier <code>.BAT</code>, <code>MCO</code> (MCO.EXE dans le dossier du programme)</td><td>DOS</td></tr>
<tr><td><code>OH86</code> seul</td><td>celui du compilateur qui a produit le .OBJ</td></tr>
</table>
<p>Mauvais environnement : le journal affiche « Commande ou nom de fichier incorrect », ou l'outil ne trouve pas ses
fichiers. Changez l'environnement et relancez.</p>
""" + _NOTE.format(r"""<b>Pour aller plus loin : l'ordinateur simulé</b><br>
• Un processeur 8086 et MS-DOS sont émulés : les compilateurs voient V30_root comme <code>C:\V30_ROOT</code>
(aussi accessible par <code>H:</code> et <code>M:</code>), et le dossier du programme comme dossier courant.<br>
• Un programme rangé hors de V30_root apparaît dans <code>C:\V30_ROOT\MTCxx\APPLI\&lt;NOM&gt;</code> (nom limité à
8 caractères).<br>
• Sous UDI, les commandes passent par un script temporaire <code>MTCNPTMP.CSD</code>, effacé à la fin, ainsi que les
fichiers de travail d'UDI.<br>
• Une compilation est interrompue au bout de 15 minutes (sécurité contre un outil bloqué) ; <b>Arrêter</b>
l'interrompt à tout moment.""") + r"""
"""),

    ("compile-result", "Résultat, erreurs et dépannage", r"""
<p>Pendant la compilation, le bandeau est <span style="color:#5C4400"><b>jaune</b></span> et le journal se remplit en direct :
c'est ce qui s'affichait à l'écran de DOSBox.</p>
<!--img:compile_result-->
<ul>
<li><span style="color:#155724"><b>Bandeau vert</b></span> : le ou les fichiers .HEX produits (nom et taille), la durée et le
nombre d'avertissements. Seuls les .HEX créés ou modifiés pendant ce lancement sont cités.</li>
<li><span style="color:#721C24"><b>Bandeau rouge</b></span> : erreurs de compilation, aucun .HEX produit, ou compilation
interrompue.</li>
</ul>
<h3>1) Liste des erreurs et avertissements</h3>
<!--img:compile_diag-->
<p>Les erreurs (✖, en rouge) et les avertissements (⚠, en brun) relevés dans le journal sont listés sous celui-ci.
Un <b>double-clic</b> amène l'éditeur sur la ligne du programme. Quand le compilateur cite le texte de la ligne au lieu de
son numéro, la ligne est recherchée dans le programme ouvert. Les avertissements n'empêchent pas la production du
.HEX.</p>
<h3>2) Fichiers produits</h3>
""" + _TABLE + r"""
<tr><th>Fichier</th><th>Contenu</th></tr>
<tr><td><code>MTCxxx.HEX</code></td><td>Le fichier à graver dans l'EPROM (27C512)</td></tr>
<tr><td><code>GEMxxx.HEX</code></td><td>Second fichier des programmes avec option graphique</td></tr>
<tr><td><code>.OBJ</code></td><td>Programme compilé, avant conversion en .HEX</td></tr>
<tr><td><code>.LST</code>, <code>.MP1</code>, <code>.MPO</code>…</td><td>Listings et tables de chargement, utiles en cas de
doute</td></tr>
</table>
<h3>3) Dépannage</h3>
""" + _TABLE + r"""
<tr><th>Message ou symptôme</th><th>Que faire</th></tr>
<tr><td>« Le dossier V30_root est introuvable ou ne contient pas UDI.EXE »</td><td>Choisir le dossier qui contient
<code>UDI.EXE</code> (bouton Parcourir…).</td></tr>
<tr><td>« La compilation nécessite le module unicorn »</td><td>Utiliser la version installée de MTC Notepad, ou installer
le module (<code>pip install unicorn</code>) pour la version Python.</td></tr>
<tr><td>« Aucun fichier .HEX n'a été généré »</td><td>Lire le journal à partir de la première erreur ; vérifier la table
et l'<a href="#compile-env">environnement</a>.</td></tr>
<tr><td>« Commande ou nom de fichier incorrect : X »</td><td>L'outil X n'existe pas dans V30_root ou dans le dossier, ou
l'environnement n'est pas le bon. Voir <a href="#compile-cmd">Commandes reconnues</a>.</td></tr>
<tr><td>Les dernières modifications ne sont pas prises en compte</td><td>Enregistrer le programme : la fenêtre le propose
au lancement.</td></tr>
<tr><td>La compilation ne se termine pas</td><td>Cliquer sur <b>Arrêter</b> ; un script qui attend une saisie au clavier ne
peut pas fonctionner en automatique : utiliser des <a href="#compile-cmd">commandes personnalisées</a>.</td></tr>
<tr><td>Le .HEX diffère de l'ancien</td><td>Normal si le programme a changé ; sinon, seules la date et l'heure de
compilation diffèrent.</td></tr>
</table>
"""),
    ("compile-inject", "Injecter dans un MTC90", r"""
<p>Un MTC90 se programme <b>par le câble série USB</b>, sans EPROM. <b>Outils &gt; Injecter dans le MTC90…</b>
(affiché pour un programme du dossier <code>mtc90</code>) envoie le fichier <b>.HEX</b> du programme dans l'automate :
plus besoin de Tera Term.</p>
<ol>
<li>Compiler le programme (le .HEX doit être à côté du .MTC).</li>
<li>Brancher le câble USB sur le port série de l'automate ; choisir le port (<b>COM4</b> en général, il est retenu).</li>
<li>Vérifier l'<b>adresse</b> du .HEX (celui du programme par défaut ; modifiable, ou <b>Parcourir…</b>).</li>
<li>Un .HEX qui sort de la mémoire FLASH du MTC90 (60000H – 7FFFFH) ou qui a été compilé pour un MTC80 / MTC86 est <b>refusé</b>.</li>
<li>Cliquer sur <b>Démarrer</b> et confirmer : MTC, fichier et date sont rappelés, avec la dernière injection de ce programme (date, poste, version du moniteur).</li>
<li>MTC Notepad fait seul la procédure du service : Entrée (<code>Mon&gt;</code>), <code>ST</code> + <code>Y</code>
(MTC STOPPED), <code>LO</code>, <code>2</code> (mémoire flash), <code>Y</code> + <code>Y</code> (effacement,
<code>Waiting</code>), puis envoi du .HEX (<code>Download started</code> … <code>Download finished</code>).</li>
<li>À la fin : <b>débrancher le PC de l'automate et redémarrer le MTC</b>.</li>
</ol>
""" + _WARN.format(r"""<b>Attention :</b> la machine est <b>arrêtée</b> et la mémoire flash <b>effacée</b> avant le chargement :
mettre la machine en sécurité. Un envoi interrompu laisse la mémoire incomplète : relancer l'injection.""") + r"""
<p><b>Sécurités</b> : le .HEX est contrôlé avant l'envoi (format Intel HEX, sommes de contrôle) ; un .HEX plus ancien
que le .MTC ou un programme non enregistré est signalé ; chaque injection est notée (date, résultat, port, poste) dans
<code>MTCxxx_injections.txt</code>, dans le dossier du programme.</p>
<p><b>Liaison</b> : 9600 bauds, 8 bits, sans parité, 1 bit d'arrêt, sans contrôle de flux (comme Tera Term). Le terminal
affiche tout l'échange ; si le MTC ne répond pas comme prévu, l'injection s'arrête à l'étape en cause et la zone
<b>Saisie</b> permet de continuer à la main. Fermer Tera Term avant : un port ne s'ouvre qu'une fois.</p>
<p>Tout ce qu'il faut savoir sur l'automate (mémoire, voyants, dépannage, raccordements) :
<a href="#mtc90">Automate MTC90</a>.</p>
"""),
]

COMPILE_EN = [
    ("compile", "Compiling a program", r"""
<p><b>Tools &gt; Compile…</b> (<b>Ctrl+F9</b>) produces the <b>.HEX</b> file to burn into
the EPROM, <b>without DOSBox</b>. The original V30_root compilers (MCO80, MCO86, MCO.EXE, OH80, OH86…) are run as they
are by a built-in emulator: the .HEX is <b>identical, byte for byte</b>, to the one produced under DOSBox.</p>
<!--img:compile_menu-->
<h3>1) In short: four steps</h3>
<ol>
<li>Open the .MTC program and <b>save</b> your changes: the compiler reads the file on disk.</li>
<li>Run <b>Tools &gt; Compile…</b> (Ctrl+F9).</li>
<li>Check the top of the window: <b>V30_root folder</b>, <b>series</b> and <b>procedure</b>. Usually everything is already
filled in and the proposed procedure is the <b>folder script</b> (GENxxx.CSD, GENxxx.BAT, COMPILE.BAT), i.e. exactly
what was run in DOSBox.<br>
<b>Exception:</b> if the open program is not the one the script compiles (archive <code>MTC515_020926.000.MTC</code>
open, script compiling <code>MTC515.MTC</code>), the <b>Standard compilation</b> of the open program is selected and the
banner says so. As the archive name is too long for the DOS tools, it is compiled under a temporary name, then the files
produced take its name (<code>MTC515_020926.000.HEX</code>): the <code>MTC515.HEX</code> of the program in service is not
changed.</li>
<li>Click <b>Compile</b>. A <span style="color:#155724"><b>green</b></span> banner shows the .HEX file(s) produced in the
program folder; a <span style="color:#721C24"><b>red</b></span> one reports a problem.</li>
<li>Under the green banner, the <b>EPROM to use</b> line recalls the EPROMs to program, the start address to enter in the
programmer and the fill rate. <b>Example:</b> “EPROM to use: 2 × 27C010 (even and odd) · start 80000H · 133 KB / 256 KB
(52 %)”. For an MTC90: no EPROM, the program is loaded by cable. If the code does not fit, the banner turns red.</li>
</ol>
<p><b>History…</b>: the last 10 successful compilations on this computer, all programs together: date, program,
controller and EPROM to use. Hovering over a line shows the program path and the .HEX name.</p>
<!--img:compile-->
<h3>2) The window at a glance</h3>
""" + _TABLE + r"""
<tr><th>Area</th><th>Purpose</th><th>Learn more</th></tr>
<tr><td><b>Program</b>: file, V30_root folder, series</td><td>Which program, with which compilers</td><td>below</td></tr>
<tr><td><b>Procedure</b></td><td>Folder script, standard compilation or custom commands</td>
<td><a href="#compile-proc">Choosing the procedure</a></td></tr>
<tr><td><b>Commands run</b></td><td>The lines actually run, editable before running</td>
<td><a href="#compile-cmd">Commands: reading, editing, customising</a></td></tr>
<tr><td><b>Environment</b></td><td>RTCS/UDI (old Intel tools) or DOS</td>
<td><a href="#compile-env">RTCS/UDI or DOS environment</a></td></tr>
<tr><td><b>Banner, log, errors</b></td><td>Result, compiler messages, jump to faulty lines</td>
<td><a href="#compile-result">Result, errors and troubleshooting</a></td></tr>
<tr><td><b>MTC90</b></td><td>Sending the .HEX to the controller through the USB serial cable</td>
<td><a href="#compile-inject">Loading into an MTC90</a></td></tr>
</table>
<h3>3) V30_root folder and series</h3>
<!--img:compile_target-->
<ul>
<li><b>V30_root folder</b>: the folder containing <code>UDI.EXE</code> and the <code>MTC80</code>, <code>MTC86</code>,
<code>MTC90</code> subfolders. Found automatically when the program is stored in <code>…\V30_root\MTCxx\APPLI\…</code>;
otherwise choose it once (<b>Browse…</b> or <b>Tools &gt; V30_root folder of the compilers…</b>): it is
remembered.</li>
<li><b>Controller series</b> (80, 86, 90): deduced from the program path. It sets the standard compilation and the ATTACH
file used; change it only if the program is stored outside V30_root.</li>
<li>The program may be <b>outside V30_root</b>, for example in your working folder on the PC or on a USB stick: its folder
is then placed virtually in <code>V30_root\MTCxx\APPLI</code>, so script paths (<code>..\..\UTIL</code>,
<code>..\..\EXC</code>) remain valid. The .HEX and listings are written to the program folder.</li>
<li><b>Program on the network</b> (J:, <code>\\server\…</code>): <b>Compile</b> is not offered, because network folders
are never changed. Copy the program folder to your working folder, open it from there, then compile.</li>
<li>Old scripts sometimes copy the tools from a <code>UTIL</code> folder that no longer exists
(<code>..\UTIL</code>, <code>..\..\..\UTIL</code>, <code>C:\V30_ROOT\MTC80\UTIL</code>…). The tools are then taken from
<code>C:\V30_ROOT\UTIL</code> and the log says so (“dossier absent : … pris dans …”); the script is not changed.</li>
</ul>
<h3>4) Good to know</h3>
<ul>
<li>The window is not modal: fix the code, save, then click <b>Compile</b> again. <b>Stop</b> interrupts a running
compilation.</li>
<li>Output files (.OBJ, .HEX, .LST…) are written to the program folder, as under DOSBox; <b>Open folder</b> shows it.</li>
<li>Two successive compilations give the same .HEX; only the compilation date and time written into some files
change.</li>
<li>The chosen procedure and the series are remembered <b>for each program folder</b>.</li>
</ul>
"""),

    ("compile-proc", "Choosing the procedure", r"""
<p>The <b>Procedure</b> list offers, in this order: the <b>scripts of the program folder</b>, the <b>standard
compilation</b> of the series, then <b>custom commands</b>. The choice fills the
<a href="#compile-cmd">Commands run</a> area and sets the <a href="#compile-env">environment</a>.</p>
<!--img:compile_proc-->
<h3>1) Folder script (recommended)</h3>
<p>Every <code>.CSD</code> (RTCS/UDI script) and <code>.BAT</code> (DOS script) file of the program folder is offered,
those starting with <code>GEN</code> first. The script is run <b>as is</b>, as in DOSBox: the command shown is
<code>SUBMIT GENxxx</code> for a .CSD, the file name for a .BAT. <b>Show script</b> displays its content.</p>
<!--img:compile_script-->
""" + _TABLE + r"""
<tr><th>Example</th><th>Series</th><th>What the script does</th></tr>
<tr><td><code>GEN125.CSD</code></td><td>80</td><td>MCO80 MTC125.MTC MEX054, then OH80 → MTC125.HEX</td></tr>
<tr><td><code>GEN377.CSD</code></td><td>86</td><td>MCO86 with SCO option, OH86, then clean-up (DEL *.MP*, *.GRF…)</td></tr>
<tr><td><code>GEN352.CSD</code></td><td>86</td><td>Graphics option: PLM86, LINK86, GENTAB, MCO86, OH86 → MTC352.HEX
<b>and</b> GEM352.HEX</td></tr>
<tr><td><code>GEN459.BAT</code></td><td>recent 86</td><td>MCO.EXE (DOS) then OH86.EXE</td></tr>
<tr><td><code>COMPILE.BAT</code></td><td>90</td><td>MCO.EXE, LINK86, OH86.EXE, then deletes the work files</td></tr>
</table>
""" + _WARN.format(r"""<b>Caution:</b> the <code>DEL</code> commands of a script really delete files, as under DOSBox.
For instance <code>GEN377.CSD</code> deletes the <code>.GRF</code> files of the folder: copy what you want to keep, or use
the standard compilation.""") + r"""
<h3>2) Standard compilation</h3>
<p>Built automatically from the series, when the folder has no script or to check a simple compilation:</p>
""" + _TABLE + r"""
<tr><th>Series</th><th>Commands</th><th>Environment</th></tr>
<tr><td>80</td><td><code>MCO80 &lt;program&gt;.MTC &lt;exec&gt;</code><br><code>OH80 &lt;program&gt;.OBJ</code></td><td>RTCS/UDI</td></tr>
<tr><td>86</td><td><code>MCO86 &lt;program&gt;.MTC &lt;table&gt;</code><br><code>OH86 &lt;program&gt;.OBJ</code></td><td>RTCS/UDI</td></tr>
<tr><td>86 with MCO.EXE in the folder, 90</td><td><code>MCO &lt;program&gt;.MTC &lt;table&gt;</code><br><code>OH86 &lt;program&gt;.OBJ</code></td><td>DOS</td></tr>
</table>
<p>The <b>table</b> (<code>.TAB</code> file of the exec) is taken from the program folder, otherwise from
<code>MTCxx\EXC</code>. <b>Always check it</b>: it must match the controller's exec. The standard compilation does not
build the graphics option (GEMxxx.HEX) nor special options (<code>SCO(…)</code>): keep the folder script for those
programs. Syntax details: <a href="#compile-cmd">Commands: reading, editing, customising</a>.</p>
<h3>3) Custom commands</h3>
<p>A free area for your own commands, <b>remembered for this folder</b> with their environment. See
<a href="#compile-cmd">Creating custom commands</a>.</p>
<h3>4) Which procedure?</h3>
""" + _TABLE + r"""
<tr><th>Situation</th><th>Procedure</th></tr>
<tr><td>The folder contains GENxxx.CSD, GENxxx.BAT or COMPILE.BAT</td><td>The script (normal case)</td></tr>
<tr><td>No script in the folder</td><td>Standard compilation, checking the table</td></tr>
<tr><td>The script calls a missing tool or deletes files to keep</td><td>Custom commands (copying the useful lines of the
script)</td></tr>
<tr><td>One-off test (other table, option…)</td><td>Edit the commands shown: the change applies to this run only</td></tr>
</table>
<p>The procedure used at the last click on <b>Compile</b> is offered again next time, for this folder.</p>
"""),

    ("compile-cmd", "Commands: reading, editing, customising", r"""
<p>The <b>Commands run</b> area shows, <b>before running</b>, the lines that will be run in the program folder: one command
per line, in order, in the <a href="#compile-env">environment</a> chosen just above. The grey text below the area tells
where the commands come from.</p>
<!--img:compile_cmds-->
<h3>1) One-off edits</h3>
<p>The commands of a script or of the standard compilation can be edited before clicking <b>Compile</b> (other table,
added option…). The change applies <b>to this run only</b>: the script file is never modified and the original commands
come back when the procedure changes or the window is reopened. To keep commands, use custom commands.</p>
<h3>2) Creating custom commands</h3>
<ol>
<li>In <b>Procedure</b>, choose the standard compilation (or the script) and <b>copy</b> its commands: the best starting
point.</li>
<li>Choose <b>Custom commands</b>, paste and adapt the lines.</li>
<li>Set the <b>environment</b>: RTCS/UDI for MCO80 / MCO86, DOS for MCO.EXE and .BAT files
(see <a href="#compile-env">RTCS/UDI or DOS environment</a>).</li>
<li>Click <b>Compile</b>. Commands and environment are remembered for this folder.</li>
</ol>
<!--img:compile_custom-->
<h3>3) Compiler syntax</h3>
""" + _TABLE + r"""
<tr><th>Series</th><th>Compilation</th><th>Conversion to .HEX</th></tr>
<tr><td>80 (UDI)</td><td><code>MCO80 MTC125.MTC MEX054</code><br>the 2nd parameter is the exec, without extension: the
file <code>MEX054.TAB</code> must exist</td><td><code>OH80 MTC125.OBJ</code></td></tr>
<tr><td>86 (UDI)</td><td><code>MCO86 MTC377.MTC MEX86033</code><br>possible option: <code>SCO(894886.SCO)</code> at the end
of the line</td><td><code>OH86 MTC377.OBJ</code></td></tr>
<tr><td>recent 86, 90 (DOS)</td><td><code>MCO MTC459.MTC M512_014</code><br>other form, from the COMPILE.BAT of MTC499:
<code>MCO 499.TMP MTC90.TAB</code></td><td><code>OH86 MTC459.OBJ</code></td></tr>
</table>
<p>The compiler produces the <code>.OBJ</code> (often a <code>.LST</code> too); the OH80 / OH86 converter turns it into the
<code>.HEX</code> to burn. Under UDI, a table of <code>MTCxx\EXC</code> is written <code>:EXC:MEX86033</code>.</p>
<h3>4) Graphics option (GEMxxx.HEX)</h3>
<p>Programs with the graphics option produce a second file, <code>GEMxxx.HEX</code>, through a longer chain. Example of
<code>GEN352.CSD</code>:</p>
<pre>PLM86 VIS352.P86
link86 vis352.obj, &amp;
:sys:mtcutil.lib to gem352.obj map print (gem352.mpo)
submit :sys:ex_v05(gem352.obj,gem352)
..\..\UTIL\GENTAB XGEM352.USR ..\..\EXC\EXCV05.86,gem352.86 xgem352.tab
MCO86 MTC352.MTC XGEM352
OH86 MTC352.OBJ
OH86 GEM352.86</pre>
<p>For these programs, use the folder script rather than rewritten commands. Creating or changing the screens: <a href="#compile-gem">Graphics option (GEM)</a>.</p>
<h3>5) Recognised commands</h3>
<ul>
<li><b>Programs</b>: under DOS, any <code>.EXE</code>, <code>.COM</code> or <code>.BAT</code> found in the program folder
then in the PATH (<code>C:\BAT ; C:\V30_ROOT ; C:\V30_ROOT\UTIL</code>); under RTCS/UDI, the Intel tools of
<code>MTCxx\UTIL</code> (MCO80, MCO86, OH80, OH86, PLM86, LINK86, LOC86…).</li>
<li><b>Internal DOS commands</b>: <code>DEL</code> / <code>ERASE</code>, <code>COPY</code>, <code>REN</code>,
<code>TYPE</code>, <code>ECHO</code>, <code>CD</code>, <code>MD</code>, <code>SET</code>, <code>PATH</code>,
<code>CALL</code>, <code>REM</code>.</li>
<li><b>Ignored</b> (compilation is automatic): <code>PAUSE</code> (no key wait), <code>CLS</code>, <code>TIME</code>,
<code>DATE</code>, <code>VER</code>, <code>GOTO</code>, <code>IF</code>, <code>FOR</code>, <code>SHIFT</code>,
<code>CHOICE</code>.</li>
<li><b>Under RTCS/UDI</b>: <code>SUBMIT name</code> or <code>SUBMIT name(param1,param2)</code> runs another .CSD script;
a line ending with <code>&amp;</code> continues on the next line.</li>
</ul>
""" + _NOTE.format(r"""<b>Going further</b><br>
• Commands keep running even if one fails (like a .BAT without tests): read the log from the <b>first</b> error.<br>
• File names follow the DOS 8.3 rule: a long name is seen truncated (<code>DECGEN_RMX.LIT</code> becomes
<code>DECGEN_R.LIT</code>). The same applies to folders, with spaces removed (<code>MTC515 - Copie</code> becomes
<code>MTC515-C</code>).<br>
• Relative script paths (<code>..\..\UTIL</code>, <code>..\..\EXC</code>) are valid, including for a program stored
outside V30_root.<br>
• A tool missing from V30_root (for instance <code>MAJ255</code>, called by some COMPILE.BAT files) is reported
“Commande ou nom de fichier incorrect” and the rest goes on.""") + r"""
"""),

    ("compile-gem", "Graphics option (GEM)", r"""
<p>The <b>GEM</b> is the graphics option of MTC series 86: the screens shown on the machine's video terminal (menus,
values, operator input). It is written apart from the MTC program, in <b>PL/M-86</b>, and produces a second file to burn,
<code>GEMxxx.HEX</code>. This page is based on the <b>MTC352</b> program and on the definition files of
<code>MTC86\SYS</code> (<code>PRCGEM_R.LIT</code>, <code>VIDRGB_R.LIT</code>).</p>
<h3>1) The files of a GEM</h3>
""" + _TABLE + r"""
<tr><th>File (program folder)</th><th>Purpose</th></tr>
<tr><td><code>VISxxx.P86</code></td><td><b>Screen source</b> (PL/M-86): the only file really written by hand</td></tr>
<tr><td><code>XGEMxxx.USR</code></td><td>List of “calli / calla” routines the MTC compiler must know (MTC352:
<code>SMTCL</code>; MTC317: <code>CVDA</code>, PUBLIC routine of <code>CVDA.P86</code>)</td></tr>
<tr><td><code>GENxxx.CSD</code></td><td>Complete compilation script (see below)</td></tr>
<tr><td><code>GEMxxx.HEX</code>, <code>MTCxxx.HEX</code></td><td>The two files produced, to burn</td></tr>
</table>
<h3>2) The compilation chain</h3>
""" + _TABLE + r"""
<tr><th>GEN352.CSD command</th><th>Result</th></tr>
<tr><td><code>PLM86 VIS352.P86</code></td><td>Compiles the screens → <code>VIS352.OBJ</code></td></tr>
<tr><td><code>link86 vis352.obj, :sys:mtcutil.lib …</code></td><td>Adds the MTC library → <code>GEM352.OBJ</code></td></tr>
<tr><td><code>submit :sys:ex_v05(gem352.obj,gem352)</code></td><td>Links with the EXCV05 exec and locates in memory (code
at D5000h) → <code>GEM352.86</code></td></tr>
<tr><td><code>GENTAB XGEM352.USR …EXCV05.86,gem352.86 xgem352.tab</code></td><td>Exec table specific to the GEM →
<code>XGEM352.TAB</code></td></tr>
<tr><td><code>MCO86 MTC352.MTC XGEM352</code></td><td>Compiles the MTC program <b>with this table</b></td></tr>
<tr><td><code>OH86 MTC352.OBJ</code> / <code>OH86 GEM352.86</code></td><td><code>MTC352.HEX</code> and <code>GEM352.HEX</code></td></tr>
</table>
<p>The MTC program is compiled with the <code>XGEMxxx</code> table built from the GEM: both .HEX files go together. After
any change to the GEM, recompile both (the script does).</p>
<h3>3) Writing a screen</h3>
<p>The screen is <b>80 columns × 25 lines</b>. Each screen is a <b>tree</b>: a list of objects of the form</p>
<pre>X, Y, COLOUR, COLOUR_2, FLAG, TYPE, @OBJECT</pre>
<ul>
<li><b>X, Y</b>: column (0-79) and line (0-24).</li>
<li><b>COLOUR</b>: background + text, e.g. <code>BCK$BLK+FOR$GRN</code> (green on black). Colours: BLK, BLU, GRN, RED,
BGR, VIO, AMB, WHI; <code>FOR$FLK</code> makes it blink.</li>
<li><b>FLAG</b>: <code>@LF(380)</code> links the object to flag <b>L380</b> of the program; in MTC352 the object takes the
first colour when the flag is 0 and the second when it is 1 (black-on-black arrows, i.e. invisible, turn green).
Without link: <code>@Nul$Tree</code>.</li>
<li><b>TYPE</b>: see the table below.</li>
</ul>
""" + _TABLE + r"""
<tr><th>Type</th><th>Effect</th><th>Example (MTC352)</th></tr>
<tr><td><code>TYP$TEXT</code></td><td>Fixed text</td><td>screen title</td></tr>
<tr><td><code>TYP$RMTC+ASC$LEN$6+TYP$UPDT</code></td><td>Shows a register on 6 characters, refreshed continuously</td>
<td><code>@REG(333)</code> = R333</td></tr>
<tr><td><code>TYP$RMTC+ASC$LEN$6+TYP$EDIT</code></td><td>Value the operator can <b>enter</b></td><td>preset R332</td></tr>
<tr><td><code>TYP$TEXT+TYP$ENTR</code> followed by <code>TYP$STRU+TYP$IACT</code></td><td>Choice confirmed by the operator,
running a routine</td><td>“ALIM RECTIF SANS DECOMPTAGE” → <code>CHOIX1</code></td></tr>
<tr><td><code>TYP$STRU+TYP$MENV</code></td><td>Vertical menu: “text → screen” list, ended by <code>@Nul$Tree</code></td>
<td>main menu</td></tr>
<tr><td><code>TYP$STRU+TYP$GBOX</code></td><td>Box / clears the area</td><td>first line of each tree</td></tr>
<tr><td><code>+TYP$LAST</code></td><td><b>Required</b> on the last object of the tree</td><td></td></tr>
</table>
<p>A text is declared with its length first: <code>DEC TEXTIM(*) BYTE DATA (25,'FLEXS IR : MENU PRINCIPAL');</code> — the
number must equal the number of characters. The home screen is set by the line
<code>DEC INIT$GEM$TREE POINTER AT (0DFFFCH) DATA(@GEM$Tree);</code>, to keep.</p>
<h3>4) Acting on the MTC program: routines</h3>
<pre>CHOIX1:PROCEDURE PUBLIC;
    IF NOT(LF(363)) THEN DO;
        CALL SMTCL(381,000H);    /* L381 = 0 */
        CALL SMTCL(380,0FFH);    /* L380 = 1 */
    END;
END CHOIX1;</pre>
<ul>
<li><code>REG(n)</code> is register <b>Rn</b>, <code>LF(n)</code> is flag <b>Ln</b>.</li>
<li>A register is written directly: <code>REG(331)=0;</code>.</li>
<li>A flag is set with <code>CALL SMTCL(n, 0FFH)</code> (to 1) or <code>CALL SMTCL(n, 000H)</code> (to 0).</li>
<li>In the MTC program, <b>declare and use</b> the R and L shown or set by the screens, like any other variable.</li>
</ul>
<h3>5) Creating the GEM of a new program</h3>
<ol>
<li>Copy <code>VIS352.P86</code>, <code>XGEM352.USR</code> and <code>GEN352.CSD</code> into the program folder, replacing
<b>352</b> with the project number in the names.</li>
<li>In <code>GENxxx.CSD</code>, also replace 352 in <b>every</b> line (VIS, GEM, XGEM, MTC).</li>
<li>In <code>VISxxx.P86</code>, rename the module (<code>VISxxx$MODULE:DO;</code> … <code>END VISxxx$MODULE;</code>) and
write your screens from the existing trees, in the <a href="#compile-p86">PL/M editor</a>: the preview shows the screen as
you go and the Problems band reports common mistakes.</li>
<li>Open the .MTC program, <a href="#compile">Compilation &gt; Compile…</a>, procedure <b>Script GENxxx.CSD</b>: the green
banner must list <b>mtcxxx.hex and gemxxx.hex</b>.</li>
<li>Burn both .HEX files on the EPROMs intended for each.</li>
</ol>
""" + _WARN.format(r"""<b>Common pitfalls:</b> a tree without <code>TYP$LAST</code> on its last object; a text length that does not
match the number of characters; a line of <code>GENxxx.CSD</code> still carrying the old number; forgetting to burn
<code>MTCxxx.HEX</code> again after changing the GEM. LINK86 warnings (WARNING 12, 26, 38, 66) also appear for MTC352
and do not prevent the .HEX files from being produced.""") + r"""
"""),
    ("compile-p86", "PL/M editor (.P86) and screen preview", r"""
<p>PL/M-86 sources (<code>.P86</code>: GEM screens, routines called by the MTC program) open in a <b>separate editor</b>,
one window per file:</p>
<ul>
<li><b>Tools &gt; Open a PL/M file (.P86)…</b>, or <b>Tools &gt; PL/M files of the program</b>;</li>
<li>the <b>GEM</b> toolbar button, shown when the program folder contains .P86 files: it opens the window directly
(the other .P86 files are listed on the left);</li>
<li>or by dropping a .P86 file onto MTC Notepad.</li>
</ul>
<p>The window has: <b>on the left</b>, the workspace with the <b>GEM files</b> (all .P86 files of the folder, with their number
of screens and routines; a click opens the file in the same window) and, below, the <b>outline</b> of the open file;
<b>in the centre</b> the code; <b>on the right</b> the screen preview; <b>at the bottom</b>, the <b>problems</b> band.</p>
<!--img:p86_window-->
<h3>1) The text</h3>
<ul>
<li>Colouring in the spirit of MTC files: <code>/* … */</code> comments in green, <code>'…'</code> texts in dark red, language
words in bold blue, GEM constants (<code>TYP$…</code>, <code>BCK$…</code>, <code>FOR$…</code>) in purple, program variables
(<code>REG</code>, <code>LF</code>, <code>SMTCL</code>) in navy, routines in orange.</li>
<li>Read-only until <b>Edit mode</b> (Ctrl+E) is on; <b>Ctrl+S</b> saves (a <code>.P86.bak</code> copy of the original is
made at the first save; DOS encoding and line endings are kept).</li>
<li><b>Tooltips</b>: a GEM constant is decoded (“TYP$EDIT = 4000H: editable by the operator”); <code>REG(332)</code>
becomes <b>R332</b> with the comment of its declaration in the MTC program; a screen object line is described
(“register R332, 6 characters, editable, (63, 13)”).</li>
<li><b>Ctrl+click</b> a routine or declaration: go there; <b>Ctrl+F</b>: find.</li>
</ul>
<h3>2) Screen preview</h3>
<!--img:p86_preview-->
<ul>
<li>Each GEM tree is drawn in <b>80 × 25</b>, with its colours; editable fields are underlined.</li>
<li><b>Click</b> an item to go to its code line; conversely, the cursor line is framed in yellow in the preview.
<b>Areas</b> outlines every item.</li>
<li><b>Menus to</b>: buttons to follow menu entries, as on the machine; <b>Home</b> returns to the start screen.</li>
<li><b>Flags set</b>: tick a flag (L380…) to see the screen when it is 1 (for instance the arrows in front of the selected
choice).</li>
<li><b>Operator panels</b> (generated screens, e.g. PUP409 / PUB409 of the FSF 150): input and output lamps are drawn; a
<b>click</b> on a lamp switches it from off (red) to on (yellow). The first operator choice is in reverse video, as under
the machine's cursor; clicking another choice moves it there.</li>
<li><b>GEM in several files</b>: the other .P86 files of the folder are read too (LINK86 links them together); a link to
a screen defined in another file opens that file in the same window.</li>
<li>The preview is an <b>estimate</b> built from the source: values at 0, one line per menu entry, colours matched to photos of real screens. It does not replace a
test on the machine.</li>
</ul>
<h3>3) Outline and problems</h3>
<ul>
<li><b>Outline</b>: screens (trees), routines, texts, MTC program variables used (shown, entered, changes a colour, read,
written), includes.</li>
<li><b>Problems</b>: declared text length different from the written text, missing <code>TYP$LAST</code>, position outside
the screen or past the right edge, object count different from the declaration, unknown <code>@…</code> name, index outside
the exec arrays, and <b>R / L used by the .P86 but missing from the MTC program</b> of the folder. Double-click: go to the
line.</li>
</ul>
<h3>4) Links with the MTC program</h3>
<ul>
<li>In the MTC editor, a variable's tooltip also names the PL/M screen or routine that uses it.</li>
<li>A variable only shown or set by a screen is no longer reported “declared but never used”.</li>
<li><b>MTC program</b> opens the folder's .MTC; <b>Compile</b> (Ctrl+F9) opens the <a href="#compile">compilation</a> window of
that program (the GENxxx.CSD script rebuilds screens and program). See also <a href="#compile-gem">Graphics option
(GEM)</a>.</li>
</ul>
"""),
    ("compile-env", "RTCS/UDI or DOS environment", r"""
<p>MTC compilers belong to two families that do not run the same way. The <b>Environment</b> setting tells how to
interpret the <a href="#compile-cmd">commands</a>. The procedure sets it automatically: change it only for custom
commands.</p>
<!--img:compile_env-->
<h3>1) RTCS/UDI: the Intel tools (series 80 and 86)</h3>
<p>MCO80, MCO86, OH80, OH86, PLM86, LINK86, LOC86 are Intel (iRMX) programs running under <b>RTCS/UDI</b>
(<code>UDI.EXE</code>, at the root of V30_root). Their scripts are the <code>.CSD</code> files. Before your commands, the
content of <code>ATTACH80.CSD</code> (series 80) or <code>ATTACH86.CSD</code> (series 86 and 90) is run
automatically:</p>
<ul>
<li><code>prefix=</code>: folder where UDI looks for the tools (<code>MTCxx\UTIL</code>);</li>
<li><code>attach</code>: logical names usable in commands, e.g. <code>:EXC:</code> (exec tables), <code>:SYS:</code>
(libraries and system scripts), <code>:USR:</code>, <code>:UTIL:</code>, <code>:LANG:</code>.</li>
</ul>
<p>In the log, UDI tools announce themselves with “RTCS/UDI V5.5”.</p>
<h3>2) DOS: MCO.EXE and .BAT files (recent series 86, series 90)</h3>
<p>MCO.EXE, OH86.EXE, LINK86.EXE, GENTAB.EXE are MS-DOS programs; their scripts are the <code>.BAT</code> files. Programs
are looked for in the program folder, then in the PATH (<code>C:\BAT ; C:\V30_ROOT ; C:\V30_ROOT\UTIL</code>).</p>
<h3>3) How to choose?</h3>
""" + _TABLE + r"""
<tr><th>The commands contain…</th><th>Environment</th></tr>
<tr><td><code>SUBMIT</code>, a <code>.CSD</code> file, <code>MCO80</code>, <code>MCO86</code>, <code>PLM86</code>, logical
names <code>:EXC:</code>, <code>:SYS:</code></td><td>RTCS/UDI</td></tr>
<tr><td>a <code>.BAT</code> file, <code>MCO</code> (MCO.EXE in the program folder)</td><td>DOS</td></tr>
<tr><td><code>OH86</code> alone</td><td>the one of the compiler that produced the .OBJ</td></tr>
</table>
<p>Wrong environment: the log shows “Commande ou nom de fichier incorrect”, or the tool does not find its files. Change the
environment and run again.</p>
""" + _NOTE.format(r"""<b>Going further: the simulated computer</b><br>
• An 8086 processor and MS-DOS are emulated: the compilers see V30_root as <code>C:\V30_ROOT</code> (also reachable as
<code>H:</code> and <code>M:</code>), and the program folder as the current folder.<br>
• A program stored outside V30_root appears in <code>C:\V30_ROOT\MTCxx\APPLI\&lt;NAME&gt;</code> (name limited to
8 characters).<br>
• Under UDI, commands go through a temporary <code>MTCNPTMP.CSD</code> script, deleted at the end with UDI's work
files.<br>
• A compilation is stopped after 15 minutes (safety against a hung tool); <b>Stop</b> interrupts it at any
time.""") + r"""
"""),

    ("compile-result", "Result, errors and troubleshooting", r"""
<p>During compilation the banner is <span style="color:#5C4400"><b>yellow</b></span> and the log fills in live: it is what
used to appear on the DOSBox screen.</p>
<!--img:compile_result-->
<ul>
<li><span style="color:#155724"><b>Green banner</b></span>: the .HEX file(s) produced (name and size), the duration and
the number of warnings. Only .HEX files created or changed during this run are listed.</li>
<li><span style="color:#721C24"><b>Red banner</b></span>: compilation errors, no .HEX produced, or compilation
stopped.</li>
</ul>
<h3>1) Errors and warnings list</h3>
<!--img:compile_diag-->
<p>Errors (✖, red) and warnings (⚠, brown) found in the log are listed below it. A <b>double-click</b> takes the editor to
the program line. When the compiler quotes the line text instead of its number, the line is searched in the open
program. Warnings do not prevent the .HEX from being produced.</p>
<h3>2) Output files</h3>
""" + _TABLE + r"""
<tr><th>File</th><th>Content</th></tr>
<tr><td><code>MTCxxx.HEX</code></td><td>The file to burn into the EPROM (27C512)</td></tr>
<tr><td><code>GEMxxx.HEX</code></td><td>Second file of programs with the graphics option</td></tr>
<tr><td><code>.OBJ</code></td><td>Compiled program, before conversion to .HEX</td></tr>
<tr><td><code>.LST</code>, <code>.MP1</code>, <code>.MPO</code>…</td><td>Listings and load maps, useful in case of
doubt</td></tr>
</table>
<h3>3) Troubleshooting</h3>
""" + _TABLE + r"""
<tr><th>Message or symptom</th><th>What to do</th></tr>
<tr><td>“The V30_root folder cannot be found or does not contain UDI.EXE”</td><td>Choose the folder containing
<code>UDI.EXE</code> (Browse… button).</td></tr>
<tr><td>“Compilation requires the unicorn module”</td><td>Use the installed version of MTC Notepad, or install the module
(<code>pip install unicorn</code>) for the Python version.</td></tr>
<tr><td>“No .HEX file was generated”</td><td>Read the log from the first error; check the table and the
<a href="#compile-env">environment</a>.</td></tr>
<tr><td>“Commande ou nom de fichier incorrect : X”</td><td>Tool X does not exist in V30_root or in the folder, or the
environment is wrong. See <a href="#compile-cmd">Recognised commands</a>.</td></tr>
<tr><td>The latest changes are not taken into account</td><td>Save the program: the window offers it when
starting.</td></tr>
<tr><td>The compilation never ends</td><td>Click <b>Stop</b>; a script waiting for keyboard input cannot run
automatically: use <a href="#compile-cmd">custom commands</a>.</td></tr>
<tr><td>The .HEX differs from the old one</td><td>Normal if the program changed; otherwise only the compilation date and
time differ.</td></tr>
</table>
"""),
    ("compile-inject", "Loading into an MTC90", r"""
<p>An MTC90 is programmed <b>through the USB serial cable</b>, without EPROM. <b>Tools &gt; Load into the
MTC90…</b> (shown for a program of the <code>mtc90</code> folder) sends the program's <b>.HEX</b> file to the controller:
Tera Term is no longer needed.</p>
<ol>
<li>Compile the program (the .HEX must be next to the .MTC).</li>
<li>Plug the USB cable into the controller's serial port; choose the port (usually <b>COM4</b>, it is remembered).</li>
<li>Check the .HEX <b>path</b> (the program's by default; can be changed, or <b>Browse…</b>).</li>
<li>A .HEX outside the MTC90 FLASH memory (60000H – 7FFFFH) or compiled for an MTC80 / MTC86 is <b>refused</b>.</li>
<li>Click <b>Start</b> and confirm: MTC, file and date are shown again, with the last load of this program (date, computer, monitor version).</li>
<li>MTC Notepad runs the department's procedure by itself: Enter (<code>Mon&gt;</code>), <code>ST</code> +
<code>Y</code> (MTC STOPPED), <code>LO</code>, <code>2</code> (flash memory), <code>Y</code> + <code>Y</code> (erase,
<code>Waiting</code>), then sends the .HEX (<code>Download started</code> … <code>Download finished</code>).</li>
<li>At the end: <b>unplug the PC from the controller and restart the MTC</b>.</li>
</ol>
<p>Everything about the controller (memory, LEDs, troubleshooting, connections):
<a href="#mtc90">MTC90 controller</a>.</p>
""" + _WARN.format(r"""<b>Warning:</b> the machine is <b>stopped</b> and the flash memory <b>erased</b> before loading: put
the machine in a safe state. An interrupted transfer leaves the memory incomplete: load again.""") + r"""
<p><b>Safety</b>: the .HEX is checked before sending (Intel HEX format, checksums); a .HEX older than the .MTC or an
unsaved program is reported; each loading is recorded (date, result, port, computer) in <code>MTCxxx_injections.txt</code>,
in the program folder.</p>
<p><b>Link</b>: 9600 baud, 8 bits, no parity, 1 stop bit, no flow control (as in Tera Term). The terminal shows the whole
exchange; if the MTC does not answer as expected, loading stops at that step and the <b>Input</b> field lets you go on by
hand. Close Tera Term first: a port can only be opened once.</p>
"""),
]
