## 1.17.8 - 2026-12-23

### Actualisation de l'affichage
- **Minimap** : le cadre de la zone visible suit maintenant tous les défilements. Il ne suivait que la molette et la barre de défilement ; il restait en place après « occurrence suivante / précédente », les touches (flèches, Page suivante…), « aller à la déclaration », la recherche, et ne changeait pas de taille au zoom (Ctrl + molette). Cause : QScintilla n'émet pas `valueChanged` de la barre de défilement pour ces défilements ; la minimap écoute aussi `SCN_UPDATEUI` (redessin seulement si la zone visible a changé), `SCN_ZOOM` et le redimensionnement de l'éditeur.
- **Comparaison, défilement synchronisé** : le volet comparé suit aussi ces défilements de l'éditeur actif (celui qui a le focus, pour éviter un aller-retour entre les deux volets) ; un clic dans la minimap fait également suivre l'autre volet.
- **Grafcet** : le cadre de l'aperçu est recalculé après le zoom « 100 % ».
- Test d'interface « 1.17.8 : actualisation après défilement ».

## 1.17.7 - 2026-12-23

### Ouverture
- **Plus de fenêtre blanche au lancement** : une fenêtre mémorisée agrandie était affichée (`showMaximized`) au tout début de sa construction, puis restait blanche pendant la création des menus, onglets, éditeurs et panneaux. L'état agrandi est maintenant mémorisé sans affichage ; la fenêtre n'apparaît qu'une fois complète.
- Avec un programme passé au lancement (double-clic sur un .MTC, « Ouvrir avec »), le chargement attend que Windows ait réellement affiché la fenêtre et qu'elle soit entièrement dessinée (au plus 2 s) ; auparavant il commençait avant le premier affichage.
- **Barre de chargement** dans la barre d'état, à chaque ouverture d'un programme : lecture du fichier, historique, déclarations, programme, version de référence, révision / explorateur. Seule la barre d'état est redessinée entre les étapes : aucune minuterie (vérification, récupération…) ne s'exécute au milieu du chargement. Elle disparaît à la fin, même en cas d'erreur.
- **Écran d'attente au démarrage** : le logo affiché au centre du logiciel quand aucun programme n'est ouvert (étapes 1 / 2, « notepad FOR MTC ») apparaît, avec le numéro de version, pendant le chargement du logiciel. Il s'affiche avant le chargement des modules de l'application ; dans l'exécutable, le lanceur affiche la même image (`splash.png`, créée par `make_assets.py` avec les polices de Windows) dès le double-clic, avant même le démarrage de Python, puis l'écran d'attente prend le relais. Si le Python de compilation n'a pas Tcl/Tk, l'exécutable est construit sans l'image du lanceur (message dans la compilation) et seul l'écran d'attente s'affiche.
- **Apparition en fondu** de la fenêtre (0,15 s), une fois entièrement dessinée, pendant que l'écran d'attente s'estompe ; il se ferme ensuite.
- Le dessin du logo est partagé entre le filigrane et l'écran d'attente (`logo_paint.py`).
- Tests d'interface « 1.17.7 : barre de chargement », « 1.17.7 : pas de fenêtre blanche à l'ouverture » et « 1.17.7 : écran d'attente et fondu ».

## 1.17.6 - 2026-12-23

### Enregistrer sous
- **Fichier > Enregistrer sous…** (Ctrl+Shift+S) : écrit le programme sous un autre nom ou dans un autre dossier (même encodage, mêmes fins de ligne), puis l'ouvre à la place de l'original, qui n'est pas modifié ; le mode Édition est conservé. Permet de faire une copie de travail d'un fichier du réseau (le dossier proposé est alors le dossier par défaut).
- Avertissements « révision inchangée » et « problèmes » comme pour Enregistrer (selon les paramètres) ; ni archive, ni incrément automatique de la révision.
- Jamais sur un lecteur réseau (message). Choisir le fichier ouvert lui-même revient à Enregistrer.
- Aide (Modifier et enregistrer, raccourcis) ; test d'interface « 1.17.6 : enregistrer sous ».

## 1.17.5 - 2026-12-23

### Performances (ralentissements pendant la saisie)
Mesures sur un programme de 10 300 lignes (60 séquences de 30 étapes, 3 000 déclarations). La vérification automatique part 1 s après la dernière frappe et bloque l'éditeur pendant son calcul.
- **Fenêtre des grafcets ouverte** : elle redessinait les 60 séquences à chaque vérification (1,2 s). Seule la séquence affichée est dessinée, les autres à leur ouverture ; l'impression, le PDF et la mise en évidence d'une variable les dessinent toutes comme avant. Vérification avec la fenêtre ouverte : 1,65 s → 0,31 s.
- **Vérification** : l'analyse des usages, l'extraction des grafcets et le menu de l'exec étaient calculés deux fois (contrôles de logique et de flux, plan du programme) ; ils le sont une fois par vérification. Les exclusions (jokers `R2*`) sont compilées une fois au lieu d'être essayées motif par motif sur chaque nom. Vérification : 0,37 s → 0,18 s ; plan : 0,08 s → 0,005 s.
- **Écrans PL/M (.P86) du dossier du programme** : le dossier était relisté, avec la date de chaque .P86, 3 fois par vérification et à chaque survol d'une variable (infobulle). Il l'est au plus toutes les 5 s, et aussitôt après l'enregistrement d'un .P86 dans MTC Notepad. Dossier local de 3 000 fichiers : survol 2,2 ms → 0,13 ms, vérification 0,47 s → 0,21 s ; l'écart est bien plus grand sur un lecteur réseau.
- Résultats des contrôles inchangés (mêmes messages) ; tests « 1.17.5 : calculs partagés et exclusions » et « 1.17.5 : grafcets dessinés à la demande » (interface).

## 1.17.4 - 2026-12-23

### Surveillance de variables
- **Minimap** : les lignes où se trouve une variable surveillée sont repérées dans la couleur de la variable (bande légère et trait au bord gauche ; les lignes modifiées gardent leur trait vert à droite). Une ligne qui contient plusieurs variables surveillées prend la couleur de la dernière surveillée. Dans les 3 onglets, le volet bas et le volet Original ; effacé avec la surveillance.
- Test d'interface « 1.17.4 : surveillance dans la minimap ».

## 1.17.3 - 2026-12-22

### Recherche d'occurrences
- Le champ de recherche n'accepte que des **majuscules** : la saisie, le texte sélectionné repris et l'historique passent en majuscules, sans déplacer le curseur. Sans « Respecter la casse » (par défaut), la recherche trouve aussi le texte en minuscules.
- Test d'interface « occurrences par onglet » complété.

## 1.17.2 - 2026-12-22

### Correction
- **Ouverture d'un programme de GME** : l'exécutable 1.17.1 affichait « No module named 'unicodedata' » (recherche du registre de révision par son commentaire, sans accents). Les accents sont maintenant retirés par une table simple, sans ce module ; un test vérifie qu'aucun module de logique ne l'importe.

### Recherche d'occurrences
- **Séquence** : chercher `0T` trouve aussi toutes ses étapes (`0T1`, `0T2`, `\0T3`…, pas `10T1`), majuscules ou minuscules. Résultats classés par étape : `0T`, puis les lignes de `0T1`, puis celles de `0T2`… ; chaque étape a un bandeau titré avec son nombre d'occurrences (`0T1 (3)`), repris à l'impression ; une ligne (ou une équation complète) qui cite deux étapes apparaît sous chacune. Auparavant, avec « Mot entier », `0T` ne trouvait pas les étapes.
- **Historique** : le champ de recherche devient une liste déroulante des 20 dernières recherches de la session, la plus récente en haut, sans doublon ; en choisir une relance la recherche. Entrée ne lance qu'une recherche.
- Tests « 1.17.2 : recherche des étapes d'une séquence » (logique) et test d'interface « occurrences par onglet » complété (historique, ordre et titres des étapes).

## 1.17.1 - 2026-12-21

### GME : entrées / sorties GIO
- **Table des mnémoniques** : les entrées / sorties des GME (`0/GIO/01`) sont affichées avec leur adresse dans la colonne Adresse et leur nom dans la colonne Nom, comme les `BI` / `BO` ; auparavant l'adresse était rangée dans le commentaire (lecture des déclarations limitée aux types de 2 lettres). Aucune distinction entrée / sortie, pas de feuille d'E/S du dossier machine, pas de plans de câblage ni d'étiquettes pour ces cartes.
- Vérifié sur MGIL7.MTC (40 E/S, carte 0) et GME021B.MTC (80 E/S, cartes 0 et 1).
- Test « 1.17.0 : programmes de GME » complété.

### Comparaison : chaque programme a ses propres déclarations
- **Volet Original** : l'infobulle d'une variable ou d'une étape (et des variables citées dans son commentaire), le Ctrl+clic et le clic droit « Aller à la déclaration » / « Copier la déclaration » utilisent les déclarations du programme comparé ; le Ctrl+clic y va dans le volet Original. Auparavant : déclarations du programme affiché. L'utilisation par un écran PL/M n'est plus indiquée pour un autre programme comparé (elle concerne le dossier du programme affiché).
- **Fiche de tests** : les variables des lignes actuelles sont décrites par les déclarations actuelles, celles qui ne figurent que dans les anciennes lignes par les déclarations de la version de référence, sur le fond rose de la colonne « avant » ; une variable des deux versions dont la déclaration a changé a ses deux lignes. Auparavant : déclaration actuelle pour toutes.
- **Rapport des modifications** : sur un GME, la révision de la version de référence est lue dans son propre registre (`R240 → R199`).
- Tests « 1.17.1 : déclarations propres à chaque version » et « 1.17.1 : déclarations du volet Original » (interface).

## 1.17.0 - 2026-12-21

### Programmes de GME (GME2, GME2+)
- **Reconnaissance** : programme rangé dans un dossier dont le nom commence par `GME` (`D:\GME2`, `…\GME2+\GME021\…`), ou dont le commentaire d'en-tête cite « GME » et qui déclare des adresses `GIO` / `MP` ou contient `$include` (un programme MTC qui cite seulement un GME dans son historique n'est pas concerné). Un dossier `mtc80` / `mtc86` / `mtc90` reste prioritaire.
- **Découpage** : séparateurs `//` suivis d'un commentaire (`//<TAB><TAB><TAB> / DECLARATIONS`, GME2) reconnus ; auparavant tout le programme arrivait dans l'onglet Historique (MGIL7.MTC).
- **`$include`** : le fichier de déclarations appelé (`GME021B.DEC`, extension quelconque) est lu dans le dossier du programme, sans tenir compte de la casse ; ses variables, séquences, adresses et routines `USER:` sont connues de la vérification. Fichier introuvable : avertissement sur la ligne `$include`. Auparavant : 72 variables signalées non déclarées dans GME021B.MTC.
- **Routines** : une routine `USER:Nom(...)` appelée sans préfixe (`ASSIGNMEASJOB('MJobA',0;L45)`) est contrôlée (nombre et type des arguments) ; libellés entre apostrophes ignorés ; virgule acceptée à la place du point-virgule (`ASSIGNMEASJOB('Jeu', 0, L50)` compilé sans erreur sur MGIL7).
- **Calculs** : fonctions `ABS` et `SIN` reconnues.
- **Registre de révision** : sur un GME, premier registre `Rnnn` déclaré dont le commentaire contient « date » et « compil… », « program… » ou « version » (sans tenir compte des accents ni de la casse) ; R255 si aucun. Relevé : R199 « date dernière compilation », R240 « Date du programme » (MGIL7), R255 « Date du la derniere version du programme » (GME021B). Ce registre remplace R255 partout : barre d'état et double-clic, vérification, révision inchangée et incrément automatique à l'enregistrement, nom des archives, rapport des modifications, cartouches (programme, grafcets, fiche d'essai, dossier machine). Programmes MTC80 / MTC86 / MTC90 : R255 comme avant.
- **Déclarations** : adresses à type long (`2/MP/16`, `4/CUSEQ/00`) ; réglages de liaison série entre crochets (`[baud=9600]`) non signalés.
- **Fichier de déclarations ouvert seul** (programme GME sans séparateur et dont l'extension n'est pas `.MTC`) : ni séparateurs, ni R255, ni variables inutilisées.
- Contrôles du menu de l'exec MTC86 non appliqués aux GME.
- **Compilation** : non proposée (compilée sur la machine, menu 4.4, F6) ; « Compiler… » n'est pas affiché dans le menu Outils.
- Aide : page « Programmes de GME ».
- Vérifié sur GME021B.MTC + GME021B.DEC et SAMPLE.MTC (GME2+), MGIL7.MTC (GME2) : plus aucune erreur ni avertissement dû au format GME.

### Tests
- Test « 1.17.0 : programmes de GME » (détection, découpage, `$include`, appels, fichier de déclarations seul, registre de révision R199 / R240).

## 1.16.0 - 2026-12-21

### Table des mnémoniques
- Adresses libres BI / BO : de **/00** à la fin de chaque carte. MTC80 / MTC86 : /31 (32 E/S) ; MTC90 : /23 pour les cartes 0, 1, 6, 7 (24 E/S) ; série inconnue : fin du groupe de 8 entamé. Auparavant, seulement entre le premier et le dernier bit déclaré.
- Séparations affichées : les adresses libres sont aussi listées, chacune à sa place dans sa carte (après l'adresse déclarée qui la précède). Auparavant, elles n'apparaissaient pas dans ce mode.
- Export Excel : les séparations affichées sont conservées (titre en gras sur fond gris, sur toute la largeur).

### Outils
- **Plans de câblage BI / BO (MTC80/86)** : classeur Excel prêt à imprimer, construit d'après les déclarations, avec la présentation des classeurs « MTC-BI » / « MTC-BO » du service et sans macro. Une feuille par carte déclarée, adresses au format xx/BI/xx, xxx/BI/xx, xx/BO/xx ou xxx/BO/xx (les scripts Excel se limitaient à BI34–BI37 et 132BO–134BO), dans la présentation de la feuille « exemple ». Connecteur z / b / d avec le nom de chaque E/S à sa broche ; une E/S libre laisse sa case vide ; un nom trop long pour sa case passe à la taille de police inférieure jusqu'à ce qu'il tienne. Classeur BI : feuille « Afficheur » (une étiquette par carte d'entrées, 8 × 4 noms, taille réelle). Réservé aux MTC80 / MTC86. Enregistrement sur ce PC uniquement.

### Relevé des valeurs SA / R
- **Ctrl+C** copie les cellules sélectionnées ; après Ctrl+A, tout le tableau avec ses titres.

## 1.15.4 - 2026-12-10

### Grafcets
- Forçage en branche : la flèche en trop au pied de la branche est supprimée ; seule reste celle au-dessus de l'étape.

## 1.15.3 - 2026-12-10

### Vérification
- Double espace dans le code (condition, action, nom déclaré) : avertissement, un seul espace attendu entre deux éléments. Les commentaires `/`, les libellés entre apostrophes, le texte après l'action et les lignes d'espaces ne sont pas contrôlés. `mco` accepte ces doubles espaces (MTC515 compile sans erreur).

### Grafcets
- Fenêtre des grafcets : bouton **Imprimer…** (aussi dans le menu clic droit du fond). Le dialogue d'impression propose la séquence affichée (par défaut) ou tous les grafcets ; même mise en page que le PDF (une séquence par page A4, avec cartouche).
- Export PNG retiré (bouton et menu clic droit).

### Tests
- Test « étape initiale en haut » mis à jour : depuis la 1.15.0, une étape 0 sans transition de sortie, dans une séquence lancée par un forçage, est une étape de fin placée en bas.

## 1.15.2 - 2026-12-10

### Grafcets
- Forçage d'une étape déjà atteinte par une transition venant du dessus (étape 0 de fin, 3T0 de MTC515) : le forçage est dessiné comme une branche à part, à gauche, réunie au tronc juste au-dessus de l'étape (convergence en OU), avec sa barre à la hauteur de celle de la transition : les réceptivités se lisent côte à côte. Auparavant, sa barre était posée sur le trait de la transition précédente.

## 1.15.1 - 2026-12-10

### Compilation
- Dossier du programme au nom trop long ou avec espaces (`MTC515 - Copie`) : les outils DOS le voient sous son nom 8.3 (`MTC515-C`), comme dans DOSBox. Auparavant, `oh86` s'arrêtait sur « Exception: 0026H Illegal Access » et aucun `.HEX` n'était produit.

## 1.15.0 - 2026-12-10

### Comparaison
- Le bouton **Original** devient **Comparer** (menu Affichage : « Comparer avec l'original »).
- À la première ouverture de la comparaison dans la session, deux bulles s'affichent brièvement (1,5 s) au centre des volets : « Glisser ici un projet pour ouvrir » à gauche, « Glisser ici un projet pour comparer » à droite.

### MTC90
- Jusqu'à 24 E/S par carte : les sorties de la carte SIO (carte 6) vont de 0 à 23, et non plus 0 à 15 (`6/BO/16` à `6/BO/23` ne sont plus signalés en erreur). Colonne Raccordement et aide MTC90 mises à jour.

### Compilation de MTC Notepad (build.bat)
- Les archives des versions précédentes sont supprimées de `release\` : il ne reste que la version en cours (programme, programme zippé, sources zippées).

### Grafcets
- **Molette** : défilement de haut en bas (et non plus zoom) ; **Ctrl+molette** : zoom ; **Maj+molette** : défilement de gauche à droite.
- **Étape 0** dessinée en haut seulement quand c'est l'étape de départ (une transition en sort). Sans transition de sortie, séquence lancée par forçage : l'étape 0 est une étape de fin, dessinée où le cycle se termine (en général en bas), sans trait de retour.
- Clic droit sur une étape : **Ajouter / Modifier le commentaire d'étape…** (mode Édition). Ligne `/ 3T20 : texte` insérée avant la première instruction qui cite l'étape ; texte vide = suppression.

### Compilation
- Programme ouvert différent de celui que compile le script du dossier (archive `MTC515_020926.000.MTC`, script qui compile `MTC515.MTC`) : **Compilation standard** sélectionnée par défaut, avec un message dans le bandeau.
- Nom de fichier trop long pour les outils DOS : compilation sous un nom provisoire 8.3, puis fichiers produits renommés au nom du programme (`MTC515_020926.000.HEX`) ; le `.HEX` du programme en service n'est pas touché.

## 1.14.2 - 2026-11-20

### Compilation
- **Compiler** (menu Outils, Ctrl+F9) est proposé pour tout programme ouvert depuis ce PC, même hors de V30_root (dossier de travail, clé USB). Les outils sont pris dans V30_root ; le .HEX et les listings sont écrits dans le dossier du programme.
- Jamais pour un fichier du réseau (J:, \\serveur\…), qui ne doit pas être modifié : un message invite à copier le dossier du programme dans son dossier de travail.
- Fin de compilation réussie : une ligne **EPROM à utiliser** rappelle les EPROM à programmer, l'adresse de début et le remplissage (MTC90 : injection par câble) ; bandeau rouge si le code ne tient pas.
- Bouton **Historique…** dans la fenêtre Compiler : les 10 dernières compilations réussies sur ce poste (date, programme, automate, EPROM à utiliser), gardées dans `%LOCALAPPDATA%\MTCNotepad\compile_history.json`.

### Enregistrement
- Quitter le mode Édition ne grise plus **Enregistrer** quand le programme a des modifications non enregistrées.

### Comparaison
- Glisser-déposer d'un fichier en mode comparaison : une bulle indique l'action, **Comparer** au-dessus du volet de droite, **Ouvrir** au-dessus du volet de gauche.

## 1.14.1 - 2026-11-10

### Entretien du code (sans effet visible)
- Contrôle complet du projet : aucun nom indéfini, aucune clé de traduction manquante, réglages et attributs cohérents entre les modules ; résultats identiques avant / après sur les 50 programmes du corpus (vérification, grafcets, menus).
- `translations.py` : les 1 170 lignes de textes de secours intégrés (dont 48 n'étaient plus à jour) sont supprimées. Le fichier `translations.csv` embarqué sert maintenant de base, et un `translations.csv` placé à côté de l'exe le complète : un fichier externe ancien ou illisible ne fait plus perdre de texte.
- `help_texts.py` : les 36 anciennes pages d'aide qui n'étaient plus affichées sont retirées.
- Code mort retiré (anciennes icônes dessinées, constantes et fonctions jamais appelées, imports inutilisés).
- L'analyse des instructions du programme n'est plus refaite quand les mêmes lignes sont analysées à la suite (vérification, contrôles par série, table des mnémoniques).
- `translations.csv` : 51 textes qui n'étaient plus utilisés sont retirés ; le fichier annexe `translations_nouvelles_cles.csv`, dont toutes les clés étaient déjà dans `translations.csv`, est supprimé.

## 1.14.0 - 2026-11-08

Objectif de cette version : l'entretien du parc existant (MTC80, MTC86, MTC90) et la transmission du savoir.

### Nouveautés
- **Injection MTC90, contrôle de la mémoire** : un .HEX qui sort de la mémoire FLASH du MTC90 (60000H – 7FFFFH, 128 Ko) ou qui a été compilé pour un MTC80 / MTC86 est refusé, avec l'explication.
- **Injection MTC90, version de l'automate** : la version du moniteur (« MTC System monitor Version 2.3a ») est lue quand le MTC l'affiche et notée dans le journal d'injection (dossier du programme, partagé entre les postes) ; alerte si elle diffère de celle de la dernière injection de ce programme ; la confirmation rappelle la dernière injection (date, poste, version).
- **Vérification selon la série** (reconnue par le dossier mtc80, mtc86, mtc90) :
  - MTC80 : écritures que ce modèle n'accepte pas (étape niée, « \ » devant une parenthèse, comparaison dans une condition, nombre décimal, « * » et « / », CALLI_NOM(…), nom littéral de flag) ;
  - limites du modèle (variables déclarées, séquences, étapes, sélecteurs SA, registres, flags E et L, variables D, entrées, sorties, cartes) ; étape au-delà de 99 ;
  - MTC90 : entrée ou sortie sur une carte inconnue ou au-delà de son dernier index (cartes 1 / 0 : 0 à 23 ; SIO 7 : 0 à 23, 6 : 0 à 15).
- **Table des mnémoniques, colonne « Raccordement »** : bornier et borne de chaque entrée / sortie sur MTC90 (1/BI/09 → bornier X2, borne 3) ; carte, index et zone d'entrées (switch / NAMUR) sur MTC80 / MTC86 ; aussi dans l'export Excel.
- **Grafcets, liens entre séquences** : bouton « Liens » (flags posés par une séquence et attendus par une autre, étapes attendues, sous-programmes) ; « ↪ 5T » dans les actions d'une étape qui appelle un sous-programme (clic : afficher la séquence) ; bulles des transitions (qui pose les flags attendus) et des étapes (qui attend ce qu'elles posent).
- **Affichage > Menus de l'automate** : aperçu des menus de l'écran de l'automate reconstitués d'après les déclarations (titres /'…', texte entre apostrophes), selon la série.
- **Barre d'état, EPROM** : alerte rouge quand le programme compilé empiète sur un autre .HEX du dossier (routines GEM…) avec un contenu différent.

### Aide
- **Toute l'aide réécrite (FR et EN)** dans le style de la formation MTC de Saint-Cyr : sections numérotées, phrases courtes, « Exemple : », « But : », « Résultat : » ; vocabulaire technique conservé et défini (évaluation, interruption, FIFO, variable externe / interne, active / passive) ; aucune tournure qui prête à l'automate une réflexion.
- Le terme **instruction** désigne une ligne « condition + actions » du programme.
- Encadré **« À retenir »** en fin des pages qui décrivent l'automate (Comprendre le MTC, MTC80 / MTC86, MTC90).
- Pages mises à jour : menu Outils, barre d'outils sans bouton Compiler, barre d'état sans encodage (Fichier > Encodage), fenêtre Recherche (double-clic = toute la hauteur, bouton Imprimer), vérifications par série, messages MTC80 / MTC90 dans « Messages de la vérification ».
- Messages de vérification MTC80 reformulés (« le MTC80 n'accepte que… »).

## 1.13.0 - 2026-11-04

### Nouveautés
- **Aide, chapitre « Automates MTC80 / MTC86 »** (aussi par Aide > Automates MTC80 / MTC86) : la famille MTC, limites et différences 8 / 16 bits (ce que le MTC80 n'accepte pas, base de temps des temporisations), matériel et cartes, mémoire et EPROM du MTC86 (code MTC à C0000H), moteurs numériques (cartes NM), outils et procédures de compilation, sécurité et modes de marche, méthode et conventions ; d'après « How to write PL/MTC programs » et la formation MTC de Saint-Cyr.
- **Aide, chapitre « Automate MTC90 »** (aussi par Aide > Automate MTC90) : présentation, mémoire et taille des programmes (FLASH 128 Ko à 6000:0H, NVR 32 Ko), chargement par le port B, voyants d'état, dépannage (dont le défaut watchdog après chargement), raccordements ; d'après le manuel utilisateur MTC90 (1993) et l'expérience du service.
- **Grafcets, forçages** : dessinés comme une transition au-dessus de l'étape (« ↯ Forçage », barre violette) avec, à côté, les conditions de chaque forçage, une par ligne, toutes affichées ; l'ancien libellé « ↯ 1T0 », trompeur, disparaît. Les colonnes voisines s'écartent pour laisser la place au texte.
- **Paramètres, aide à l'écriture des actions** (activée par défaut) : après une action d'une variable déclarée (« ⇥YV12 »), Entrée ajoute « ⇥ commentaire » de sa déclaration ; Entrée encore : nouvelle ligne.
- **Paramètres, espaces automatiques** (désactivé par défaut) : en tapant & ou # dans une condition, un espace de chaque côté.
- **Fichiers récents** : un même fichier n'apparaît qu'une fois (même écrit autrement : casse, / ou \) ; bulle avec le chemin complet.
- **Recherche** : lignes des colonnes et trait entre deux résultats, plus de bande blanche à gauche, colonnes « Ligne » et « Usage » centrées, bouton Imprimer à droite ; pas de trait à l'intérieur d'une équation ; double-clic sur le bandeau de la fenêtre : agrandie sur toute la hauteur de l'écran (largeur inchangée), puis remise à sa taille (pour l'ancrer : la faire glisser sur un bord).
- **Barre d'état** : police et encodage retirés (l'encodage passe dans Fichier > Encodage) ; « Mode : Visualisation » / « Mode : Édition » sans « (sécurisé) » ni « (modifiable) ».
- **Éditeur** : variable sélectionnée, flèches ▲ ▼ au-dessus de la minimap vers l'occurrence précédente / suivante.
- **Grafcets, bulle d'une action** : l'équation complète du programme, étape comprise, sur une seule ligne (« (1T1 # 1T15) & L103 ⇒ L102 »).
- **Grafcets, actions sur plusieurs étapes en OU** : « (1T1 # 1T15) & L103 → L102 » est maintenant dessinée sur 1T1 et sur 1T15 (avant : sur 1T1 seulement).
- **Grafcets, cadre « Hors étapes »** : les actions conditionnées seulement par des étapes non actives (« \1T0 & \1T1 & LT16 → E201 ») sont listées sous le grafcet (avant : nulle part).

### Corrections
- **Table des mnémoniques** : tri naturel (DT2/LT2, DT3/LT3 … DT25/LT25 ; R9 avant R10) au lieu d'un tri caractère par caractère.
- **Problèmes** : un caractère interdit dans un calcul (« R10=&5 ») est signalé en erreur.
- **Injection MTC90, fenêtre** : adresse du .HEX modifiable (saisie ou Parcourir…, celui du programme par défaut) ; bouton « Injecter » renommé « Démarrer » ; alerte « liaison perturbée » quand le MTC envoie des caractères illisibles (câble, connecteur, adaptateur USB) ; automate déjà arrêté accepté (le moniteur redémarre après ST / Y, sans « MTC STOPPED ») ; à la fin, le nombre d'octets annoncé par le MTC (« 31997 bytes received ») est lu, affiché et noté dans le journal.
- **Injection MTC90** : les questions oui / non du moniteur sont reconnues sous toutes leurs formes (« (Y/N) », « ( Y / [N] ) » du MTC955) ; terminal avec retour à la ligne.

## 1.12.0 - 2026-11-03

### Nouveautés
- **Barre d'outils** : Grafcets, Relevé, Notes et Schémas grisés tant qu'aucun programme n'est ouvert ; bouton « Plan » retiré (le plan reste dans le menu Affichage, Ctrl+Maj+O) ; bouton « Compiler » retiré (Outils > Compiler…, Ctrl+F9).
- **Menu « Compilation » renommé « Outils »** (Compiler, PL/M, Injecter dans le MTC90, dossier V30_root des compilateurs).
- **Titre de la fenêtre** : un dossier de plus pour un programme de V30_root (« V30_root/mtc86/appli/MTC492/MTC492.MTC »).
- **Programme** : le texte après la deuxième tabulation d'une ligne (« condition ⇥ action ⇥ commentaire ») est coloré comme un commentaire.
- **Recherche** : Ctrl+F sur une variable (curseur dessus ou sélection) lance directement la recherche de ses occurrences.
- **Grafcets, bulles** : elles restent affichées tant que la souris est sur la zone (transition, action, étape ; sur une condition, le mot survolé). Une action affiche la même bulle qu'une transition : condition avec des espaces autour des opérateurs, actions, commentaires et tableau des déclarations des variables citées.
- **Grafcets, commentaires d'étape** : une ligne de commentaire « / 3T20 : Commentaire » (n'importe où dans le programme, ignorée par le compilateur) s'affiche en tête du rectangle d'actions de l'étape, en italique, et dans la bulle de l'étape.
- **Grafcets, actions** : les actions de même condition sont regroupées (« condition ⇒ YV1, YV2, L5 ») ; une ligne trop longue continue sur la suivante au lieu d'être coupée ; lignes plus longues (48 caractères) et jusqu'à 16 lignes avant « … (+n) ».
- **Grafcets, PDF** : enregistré par défaut dans le dossier du projet dans V30_root ; chaque grafcet est centré dans la page.

## 1.11.0 - 2026-11-03

### Nouveautés
- **EPROM dans la barre d'état** (MTC série 80 et 86) : EPROM à programmer, adresse de début à saisir dans le programmateur (celle du .HEX) et remplissage, ex. « EPROM : 2 × 27C010 (paire et impaire) · début 80000H · 133 Ko / 256 Ko (52 %) » ; série 80 (8000H) : 2 × 27C512 n° 1 et n° 2 ; série 86 : 80000H → 2 × 27C010, C0000H → 2 × 27C512, paire et impaire ; en rouge si le code ne tient pas ; mise à jour après chaque compilation ; détail (fichier, date, plage d'adresses) en infobulle.
- **Injection MTC90** (Compilation > Injecter dans le MTC90…, pour un programme du dossier mtc90) : envoie le .HEX dans l'automate par le câble série USB, sans Tera Term. La procédure du service est faite pas à pas (Entrée → Mon>, ST + Y, LO, 2 = mémoire flash, Y + Y = effacement, attente de « Waiting », envoi du .HEX jusqu'à « Download finished ») avec un terminal qui montre tout l'échange, l'étape en cours et la progression ; liaison 9600 bauds, 8 bits, sans parité, 1 bit d'arrêt, sans contrôle de flux, RTS et DTR actifs ; port retenu (COM4). Sécurités : confirmation (MTC, fichier, date ; la machine est arrêtée et la flash effacée), contrôle du format Intel HEX (sommes de contrôle), alerte si le .HEX est plus ancien que le .MTC ou si le programme n'est pas enregistré, journal `MTCxxx_injections.txt` dans le dossier du programme ; en cas de réponse inattendue, arrêt à l'étape en cause et saisie manuelle possible.
- **Grafcets, convergence avancée** : de longues liaisons vers une même étape se rejoignent dès que leur transition est passée, par une ligne de convergence (trait noir légèrement gras), au lieu de descendre côte à côte jusqu'à l'étape (MTC409 11T25) ; gardée seulement si la ligne n'est coupée par aucun trait et si elle n'ajoute aucun croisement. Une condition est placée de préférence là où elle est plus proche de sa barre que d'une barre voisine. Retours : des retours voisins vers une même étape (MTC46 10T10, 10T11 → 10T9) sont réunis sous leurs transitions par une ligne de convergence, puis un seul trait remonte (mêmes garde-fous) ; le côté de chaque retour tient compte des troncs des autres retours, pour éviter qu'un retour ne traverse les autres (MTC46 10T1 → 10T2 part à gauche).
- **Schémas électriques** : nouveau bouton (barre d'outils et menu Fichier, icône : bobine de contacteur) qui ouvre le dossier DAO du MTC : <dossier>\MTC80|MTC86|MTC90|MTC2000\<sous-dossier dont le nom contient le numéro du MTC>, sinon le dossier de la série ; dossier réglable dans les Paramètres (J:\DGBB\Methodes\Automatismes\Program\DAO\Dossiers par défaut).
- **Mnémoniques** : une déclaration double a un type double : DT/LT pour DT8/LT8, LR/R pour R450/LR450 ; un R seul reste R et une temporisation sur module (DT1/LT1 16/TM/00) reste TM ; le bouton et le titre portent le type complet (BI, BO, DT/LT, E, L, LR/R, R, SA, T, TM) ; BI, BO et TM (xx/TM/yy) gardent une colonne Adresse et une colonne Nom, les autres variables n'ont qu'une colonne (leur nom, dans la colonne Adresse) ; la colonne Nom est masquée quand aucune variable BI, BO ou TM n'est affichée ; colonnes L et E avant le commentaire (aussi dans l'export Excel).
- **Panneaux** : plan du programme ouvert par défaut, sous l'espace de travail, sur un tiers de la hauteur (hauteur mémorisée) ; groupes du plan et des fichiers du projet fermés par défaut (état conservé) ; date des fichiers .MTC dans l'arborescence ; clic droit sur un autre programme .MTC : « Comparer avec … » (affiché à droite, dans le volet Original) au lieu de « Afficher le fichier dans l'explorateur ».
- **Grafcets** : impression / PDF avec un cartouche plus petit, en bandeau en bas ou en colonne à droite, et l'orientation de page qui donne le grafcet le plus grand ; « Ajuster » centre le grafcet, étape initiale en haut de la fenêtre ; l'étape initiale est toujours dessinée en haut, même quand sa séquence est lancée par un forçage (le retour vers elle est un retour) ; « Ajuster » garde entiers les retours qui arrivent au-dessus de l'étape initiale ; le bouton Plan remet le plan sous l'espace de travail s'il avait été glissé en onglet, à sa hauteur mémorisée ; l'auto-test ne remplit plus la liste des fichiers récents ; bulle d'une transition : déclarations en colonnes alignées (nom, adresse, commentaire, Num), sans retour à la ligne ; grafcet : les branches d'une divergence sont rangées dans l'ordre de leurs cibles (moins de croisements) et assez écartées pour que leurs transitions ne se touchent pas (MTC409 11T22) ; tout croisement a son petit pont, y compris entre deux branches d'une même étape ou deux retours vers une même étape ; une étape d'une autre séquence activée depuis une étape (« 2T9 → 3T1 ») figure dans les actions de l'étape ; bulle d'une transition : condition avec un espace autour des opérateurs et, dessous, la déclaration de chaque variable.
- **Titres R / r** : R écrit « /*****         TITRE         ***** », r « / ----- Titre ----- » ; les anciens titres restent reconnus (et sont réécrits par le bouton).
- **Recherche** : vidée à la fermeture du projet (et à l'ouverture d'un programme d'un autre dossier).
- **Contrôles** : un flag seulement remis à 0 (jamais mis à 1 ni lu) est signalé « déclaré mais pas utilisé » et non plus « écrit mais jamais lu » ; un flag lu par un écran GEM ou une routine PL/M n'est plus signalé « jamais lu ».

### Corrections
- **Compilation avec MCOvml** (MTC492, scripts de MTC500) : « Fatal error … First separator not found », puis « run-time error R6003 - integer divide by 0 », alors que le script fonctionne sous DOSBox. Deux défauts de l'émulateur DOS intégré : une erreur DOS rendue à un programme qui a détourné l'interruption 21h perdait son indicateur d'erreur (l'ouverture ratée de SCO.MCO passait pour réussie) ; après la lecture d'un overlay dans un exécutable, le code recopié en mémoire n'était pas toujours pris en compte. Le .HEX produit est identique, octet par octet, à celui de DOSBox (MTC492 ajouté au test de non-régression de la compilation).
- **Compilation ratée : le .HEX n'est plus perdu.** Un script commence souvent par « del mtcxxx.hex » ; si la compilation échoue (ou est arrêtée), l'ancien .HEX est remis en place, inchangé et avec sa date, et le bandeau le signale.

## 1.10.0 - 2026-11-01

### Nouveautés
- **Bloc-notes du MTC** (Affichage, barre d'outils « Notes ») : un bloc-notes (fond blanc cassé) par numéro de MTC (MTC034\MTC34.MTC et ses archives partagent la même note), enregistré automatiquement sur le poste (`%LOCALAPPDATA%\MTCNotepad\notes`) ; il s'affiche tout seul à l'ouverture d'un programme qui a une note.
- **Mise à jour** : vérification au démarrage activée par défaut (une nouvelle version sur J: est proposée).
- **Rapport de modifications** : seulement les modifications du programme, chacune avec ses équations complètes (lignes modifiées en gras, reste de l'équation en gris) et, en dessous, un tableau des déclarations des variables citées.
- **Mnémoniques** : DT/LT (et toute déclaration à plusieurs noms) sur une seule ligne ; option « Séparations » (ordre du fichier avec les titres de la partie déclarations) ; adresse affichée pour les BI et BO seulement ; colonnes **L** (lue) et **E** (écrite, vide pour les BI) ; clic droit : copier le nom, le commentaire ou la ligne de déclaration, références, aller à la déclaration ; en mode Édition, nom, adresse et commentaire modifiables directement dans la table (clic sur la cellule sélectionnée ou F2, annulable par Ctrl+Z dans l'éditeur).
- **Recherche d'occurrences** : bouton **Imprimer** ; pas d'espace entre les résultats de l'Historique et des Déclarations ; espaces ajoutés à l'affichage autour des opérateurs du programme (`SQ1&L5` → `SQ1 & L5`) ; cases à cocher sur une même ligne quand la place le permet.
- **Clic droit sur une variable** : « Copier la déclaration ».
- **Compilation** : bouton affiché seulement pour un programme de V30_root ; avertissement si le contrôle signale encore des erreurs ou avertissements.
- **Espace de travail** : hauteur de la zone haute ajustée au nombre de fichiers ; dates des fichiers du projet juste après leur nom (la colonne n'est plus élargie par le titre de rubrique).
- **Plan du programme** : séquences et lignes `/'` repliées par défaut ; rubrique renommée « Lignes /' ».
- **Problèmes** : flag L mis à 1 mais jamais remis à 0 signalé (comme les sorties BO).
- **Grafcets** : divergences centrées sous l'étape du dessus, branches à égale distance, branche du milieu dans l'axe ; Ctrl+F place le curseur dans la zone « Variable » ; la souris sur une variable d'une condition affiche le commentaire de sa déclaration ; option « Conditions sur une ligne ». Lisibilité : les conditions de passage et les conditions d'actions sont écrites sans l'étape source, déjà portée par le dessin (« 4T1 & \SQA9 » → « \SQA9 », texte complet au survol) ; actions colorées (vert = mise à 1, rouge = remise à 0, bleu = calcul / temporisation) ; conditions jamais coupées au bord gauche du dessin. Mise en page : deux étapes qui se suivent sans divergence sont alignées et leur transition est posée au milieu de la liaison ; une liaison fait au plus deux coudes (branches d'une divergence directement vers leur cible, sauts en avant droits) ; conditions écrites sur le moins de lignes possible (environ 40 caractères par ligne) et placées au plus près de leur barre ; une transition portée par plusieurs blocs (« — ou — ») a chaque alternative écrite sans l'étape source. Une liaison et un retour ne se touchent plus et ne se superposent plus (barres des retours placées à un endroit libre, sans que la ligne de divergence traverse une liaison ; deux retours partant en sens opposés à des hauteurs différentes) ; une arrivée à l'horizontale au-dessus d'une étape finit par un petit trait vertical avant la flèche. Une barre de transition n'est jamais posée sur un coude (14 px d'écart au moins avec un coude ou une ligne de divergence) ; le côté de chaque retour est choisi pour limiter les croisements avec les liaisons ; les conditions restent au plus près de leur transition : place réservée entre les étapes selon la hauteur des conditions, divergences élargies selon leur largeur, barres posées sous le rectangle d'actions, condition d'un retour gauche écrite à gauche. Les croisements sont dessinés avec un petit pont (aucun contact entre les deux traits) ; la largeur est utilisée pour écrire les conditions : les barres des retours se placent après la condition de la branche voisine et les couloirs sont repoussés pour laisser la place à leur propre condition. **Règle d'or : une ligne de divergence ou de convergence n'est jamais coupée** (la mise en page est refaite tant qu'il en reste une : couloir de retour repoussé à l'extérieur, réserve agrandie ou partie du dessin écartée) : une branche quitte la divergence avant une liaison étrangère (le croisement se fait alors sur un trait de liaison, avec un pont), une convergence qui serait coupée est rejointe à mi-hauteur, et ce qui gênerait la divergence des retours est écarté. Volet des séquences plus étroit (titres raccourcis, complets en infobulle) : plus de place pour le dessin.
- **Nouveaux contrôles (avertissements, toujours actifs)** : temporisation lancée mais jamais testée (était une information), `LT` testé alors que la temporisation n'est jamais chargée, condition qui exige deux étapes d'une même séquence (jamais vraie : une seule étape est active à la fois), bloc qui active deux étapes d'une même séquence (seule la dernière reste active), séquence bloquée (étape sans transition de sortie et aucun forçage pour relancer la séquence).
- **Exports Excel** : bouton « Exporter Excel » dans la fenêtre Mnémoniques (tableau affiché, filtre en cours, colonnes Lue / Écrite) ; dans le Dossier machine, colonnes Lue / Écrite dans la feuille Mnémoniques et nouvelle feuille « Anomalies » (contenu du panneau Problèmes).
- **Aide des fenêtres Grafcets et Écrans de l'exec** : le petit texte gris sous la fenêtre est remplacé par un bouton « ? » qui ouvre l'aide dans une fenêtre lisible (une idée par ligne).
- **Grafcets, renvois** : la case « Renvois » est cochée par défaut et transforme tous les retours en renvois « ↑ étape » / « ↓ … », sauf les retours courts (1 ou 2 étapes). **Couleurs des actions** : nouvelle option Paramètres > Grafcets, décochée par défaut (actions en noir).
- **Grafcets** : les lignes de divergence et de convergence sont tracées en trait légèrement gras, d'une seule couleur (noir) sur toute leur largeur ; un retour n'est coloré (bleu) qu'à partir de la divergence qu'il quitte et jusqu'à la convergence où il arrive (le tronc sous l'étape et l'arrivée commune sur l'étape restent noirs).
- **Grafcets, divergences équilibrées** : les branches d'une divergence sont rangées selon la direction de leur étape d'arrivée (un saut vers une étape située à droite part à droite) ; échanges de voisins qui réduisent les croisements entre liaisons ; deux traits verticaux ne passent plus collés l'un à l'autre.
- **Enregistrement** : option (Paramètres) pour incrémenter R255 automatiquement (JJMMAA.xxx) s'il est daté du jour et non modifié ; l'éditeur PL/M archive l'original à la première sauvegarde comme les programmes .MTC (NOM_JJMMAA.nnn.P86, selon le réglage d'archivage).
- **Repère DECLARATIONS** (bouton D) : plus de message de confirmation ; les onglets Historique et Déclarations sont mis à jour tout de suite, sans enregistrer (à l'insertion comme à la suppression du repère).

- **Écrans de l'exec** (d'après les photos de MTC358) : menu principal « MODE MTC - MENU PRINCIPAL » et ses quatre menus : **Registres/SA** (« REGISTRES NON INCLUS DANS UN GROUPE » et « SA-SWITCHS NON INCLUS DANS UN GROUPE » quand il y a des registres / SA hors groupe, « REGISTRES SYSTEME » sauf exec EXCV10), **Séquences/L-flags** (flags logiques système, flags associés, groupes de flags L, groupes de séquences), **Entrée/Sortie** (groupes de sorties BO puis d'entrées BI), Diagnostics ; titre du programme repris du premier groupe vide « /'TITRE » suivi de « /'' » (ou de la ligne « /ESC R/' ») ; heure au format de l'automate (16.35.05) ; bouton « Menu principal ». **Clavier ASERTI** sous l'écran (touches cliquables, ou clavier du PC) : ↑ ↓ pour choisir, EX pour entrer dans un menu ou un groupe (liste de ses variables : nom, valeur, commentaire), MENU PRINCIPAL pour remonter d'un niveau, SA / L / R / E / T + numéro + ENVOI pour aller à une variable, chiffres + ENVOI pour simuler une saisie de valeur, PUPITRE et MODE PRODUCTION/MTC vers les écrans GEM ; touche sans effet : « E020 Invalid key in keyboard input ».

### Corrections
- **Fenêtre de recherche perdue** après le débranchement d'une station d'accueil ou d'un écran : elle est ramenée sur un écran présent (Ctrl+F la retrouve toujours).
- **Grafcets, « Ajuster »** : le bord gauche du grafcet n'est plus masqué.

## 1.9.2 - 2026-10-28

### Nouveautés
- **Recherche d'occurrences** : panneau flottant par défaut (double-clic sur le titre pour l'ancrer) ; noms d'onglet (Historique, Déclarations, Programme) sur toute la largeur, jamais coupés ; colonne Usage en lettres : D déclaration, L lue, E écrite, C commentaire (nom complet en infobulle). Option **Équations complètes** (cochée par défaut) : dans le programme, chaque équation où la variable apparaît est affichée en entier, sur plusieurs lignes comme dans le programme, avec un fond uniforme par équation, blanc et gris en alternance comme les lignes de la liste ; léger espace entre deux résultats ; double-clic sur n'importe quelle ligne : la valeur cherchée est sélectionnée dans l'éditeur ; souris sur une variable : sa déclaration en infobulle ; seule la valeur cherchée est en gras (lignes de la variable en couleur, résumé « conditions ⇒ actions » en infobulle).
- **Espace de travail** : les fichiers `.MAN` sont rangés dans « Écrans et routines PL/M » (ouverts dans la visionneuse colorée MTC) ; « Résultats et listings » devient « Résultats de compilation ».
- **Écrans de l'exec** : bouton **Exec** seulement pour les MTC à terminal vidéo, reconnus au script de génération du dossier (exec `EXCVnn`, écrans GEM `XGEM…` / .P86) : pas de bouton pour les séries 80 et 90 ni pour les série 86 à afficheur deux lignes (MTC033, MTC459… : tables `M512/M522/M525_014`). Écran fidèle à l'exec : anglais (`EXCV11`, « MTC-Registers/SA » + « System registers ») ou français (`EXCV10`, « MTC-REGISTRES/SA », sans « System registers ») ; titre du programme en haut à gauche (ligne `/…/'TITRE` de l'historique, vérifié sur MTC409) ; exec détecté indiqué sous l'écran.

### Corrections
- **Fichier sur le réseau (non modifiable)** : le crayon du mode Édition est gris (programme, éditeur PL/M et visionneuse) ; un clic explique toujours pourquoi.
- **Nom du programme différent de son dossier** (MTC034\MTC34.MTC) : l'ouverture par numéro trouve le projet (« 34 », « 034 » ou « MTC034 », zéros de tête ignorés) et, si aucun fichier ne porte le numéro, propose les .MTC du dossier ; l'éditeur PL/M retrouve aussi le programme du dossier.

## 1.9.1 - 2026-10-27

### Nouveautés
- **Fenêtre de l'éditeur PL/M réorganisée** : à gauche l'espace de travail (fichiers .P86 du GEM avec leur nombre d'écrans et de routines, un clic ouvre le fichier dans la même fenêtre) et, en dessous, le plan ; au centre le code ; à droite l'aperçu ; en bas le bandeau des problèmes.
- **Recherche d'occurrences** : résultats rangés par onglet (Historique, Déclarations, Programme, avec leur nombre) et en colonnes Ligne / Usage / Texte.
- **Poignées de redimensionnement** : petits points sur les séparateurs des panneaux (espace de travail, plan, occurrences…) et des volets.
- **Comparer en glissant** : quand l'original est affiché, un programme déposé sur le volet de droite est comparé au programme ouvert (comme « Comparer avec un autre fichier »).
- **Plan du programme** : son état (affiché ou non) est retrouvé à l'ouverture ; écran scindé : le plan, les occurrences et les mnémoniques agissent sur la vue utilisée en dernier.
- **Espace de travail** : vide avec un bouton « Ouvrir un programme… » quand rien n'est ouvert ; zone haute limitée aux fichiers .MTC ; rubrique des routines PL/M repliée ; les programmes .MTC portent l'icône de MTC Notepad dans l'arborescence.
- **Écrans de l'exec** : l'ancien « Menu de l'exec » devient « Écrans de l'exec » ; nouveau bouton **Exec** dans la barre d'outils, à gauche du bouton **GEM** (aussi dans Affichage), qui ouvre l'écran « MTC-Registers/SA » dans une fenêtre séparée. Seulement pour les programmes série 86.
- **Bouton Écrans renommé GEM** : il ouvre directement l'éditeur PL/M (les autres .P86 du GEM sont listés à gauche de la fenêtre) au lieu de proposer une liste.
- **Espace de travail** : la rubrique « Programmes MTC » des fichiers du projet disparaît (doublon avec l'arborescence du haut).
- **Groupes du menu de l'exec (`/'` … `/''`)** : lignes colorées à part (orange gras, l'automate les lit) ; infobulle avec la place du groupe dans le menu « MTC-Registers/SA », Ctrl+clic pour l'y ouvrir ; rubrique « Lignes /' » dans le plan (toutes les lignes `/'`, dépliée) ; contrôles : groupe non fermé, groupe vide, titre trop long, `/'` dans la partie programme, registres hors groupe.
- **Plan du programme** : rubrique Routines repliée par défaut.
- **Encodage** : clic droit sur l'encodage dans la barre d'état pour rouvrir le fichier avec un autre encodage ou le convertir au prochain enregistrement (contrôle des caractères non représentables).
- **Fichiers .MAN** (code MTC des commandes manuelles, généré avec les pupitres GEM) : rubrique à part dans les fichiers du projet ; la visionneuse les colore comme un programme MTC et donne en infobulle la déclaration des variables (programme ouvert du même dossier).
- **Espace de travail** : Transfert.txt et MODIF.txt ne sont plus affichés ; clic droit pour ouvrir le dossier dans l'explorateur (ou y afficher le fichier cliqué).

### Corrections
- **Boutons R / r** : ils ne transforment plus une ligne `/'` (titre de groupe lu par l'exec) en repère de plan.
- **Comparer en glissant** : le dépôt directement sur le texte du volet Original ouvrait le fichier au lieu de le comparer.
- **Éditeur PL/M** : un écran à nombreux liens de menu (VIS409) élargissait le panneau d'aperçu jusqu'à masquer le code ; les boutons de menu et les flags sont maintenant dans des bandes défilantes et le code garde sa place.

## 1.9.0 - 2026-10-26

### Nouveautés
- **Éditeur PL/M (.P86)** : les sources PL/M-86 (écrans GEM, routines appelées par le programme MTC) s'ouvrent dans une fenêtre séparée (Compilation > Ouvrir un fichier PL/M, Compilation > Fichiers PL/M du programme, bouton « Écrans » de la barre d'outils quand le dossier du programme en contient, ou glisser-déposer). Texte coloré (commentaires, textes, mots-clés, constantes GEM, variables REG / LF, routines), lecture seule hors mode Édition, enregistrement sûr (copie .P86.bak, encodage et fins de ligne DOS conservés), recherche, Ctrl+clic vers une routine ou une déclaration.
- **Aperçu des écrans GEM** (80 × 25, couleurs) : choix de l'écran, navigation par les menus, flags L à cocher pour voir les couleurs qui en dépendent, clic sur un élément = ligne du code, ligne du curseur encadrée dans l'aperçu ; rendu estimé à partir de la source.
- **Plan et problèmes du .P86** : écrans, routines, textes, variables du programme MTC, inclusions ; contrôles : longueur annoncée des textes, TYP$LAST manquant ou en trop, position hors écran ou débordante, nombre d'objets, noms @ inconnus, indices REG / LF hors tableaux, variables absentes du programme MTC du dossier.
- **Infobulles .P86** : constantes GEM décodées, objets d'écran décrits, REG(n) / LF(n) traduits en Rn / Ln avec la déclaration du programme MTC.
- **Liens MTC ↔ écrans** : l'infobulle d'une variable du programme MTC indique l'écran ou la routine PL/M qui l'utilise ; une variable seulement affichée ou commandée par un écran n'est plus signalée « jamais utilisée ».
- Aide : page « Éditeur PL/M (.P86) et aperçu des écrans » ; page « Option graphique (GEM) » complétée (rôle du fichier XGEMxxx.USR, d'après MTC317).
- **Fichiers du projet** dans l'espace de travail : sous l'arborescence des dossiers, les fichiers texte du dossier du programme rangés par rôle (programmes MTC, écrans et routines PL/M, sources assembleur, scripts de compilation, résultats et listings, notes, autres, sauvegardes), avec date et infobulle ; les fichiers binaires (outils, objets, exécutifs, tableurs) sont seulement comptés. L'espace de travail s'affiche à l'ouverture d'un programme.
- **Visionneuse texte** : double-clic sur un script, un listing, une note ou un HEX = fenêtre séparée en consultation (Ctrl+E pour modifier, copie .bak, encodage DOS / Windows et fins de ligne conservés), coloration des scripts, de l'assembleur et des enregistrements HEX (somme de contrôle fausse en rouge), recherche.
- **Éditeur PL/M : GEM en plusieurs fichiers et pupitres générés** (validé sur MTC409 / FSF 150, comparé à la photo de l'écran) : les autres .P86 du dossier sont lus avec le fichier ouvert (noms PUBLIC connus, plus de fausses « références inconnues » ; un lien vers un écran d'un autre fichier ouvre ce fichier) ; noms déclarés dans les fichiers inclus (NVR409.INC) reconnus ; tables de textes des pupitres GENPUP (`@TEXT0(41)`) et voyants d'entrées / sorties (TYP$BITI / TYP$BITO) affichés dans l'aperçu ; un arbre plus court que sa dimension n'est plus qu'un avertissement.
- **Menu de l'exec (registres)** (Affichage) : aperçu de l'écran « MTC-Registers/SA » de l'automate, construit à partir des groupes `/' TITRE` … `/''` du programme (validé sur la photo de MTC448 : mêmes 18 groupes, même ordre, mêmes décalages) ; pages, clic vers le titre du groupe, remarques (titre trop long, groupe vide, registre hors groupe).
- **Aperçu des pupitres** : voyants d'entrées / sorties allumés (jaune) ou éteints (rouge) au clic ; premier choix de l'opérateur en vidéo inverse, comme sous le curseur de la machine.
- Aide : page « Espace de travail et fichiers du projet » ; page « Menu de l'exec (registres) » ; aperçu des pupitres et GEM en plusieurs fichiers.
- Auto-test : analyse d'un .P86 d'exemple et ouverture de l'éditeur ; classement des fichiers d'un dossier et visionneuse.


### Corrections
- **Exe : fermeture brutale pendant une compilation sous UDI** (GEN352.CSD), alors que la même compilation passait avec `python main.py` : l'émulateur (code natif Unicorn) peut provoquer une erreur que Python ne peut pas intercepter. La compilation tourne désormais dans un **processus séparé** (`compile_worker.py`) : MTC Notepad ne peut plus être fermé par l'émulateur ; un arrêt brutal est affiché dans la fenêtre Compiler avec son code Windows et les messages du compilateur, et copié dans `%LOCALAPPDATA%\MTCNotepad\mtc_notepad_plantage.log`. Pile de 64 Mo pour l'émulateur et mémoire du PC émulé alignée sur une page (exigence d'Unicorn sous Windows). Variable d'environnement `MTC_COMPILE_INPROC=1` : ancien fonctionnement, pour comparaison. **Cause trouvée** : le chargeur de PyInstaller active le « Control Flow Guard » de Windows, qui arrête l'émulateur Unicorn (code machine généré à la volée) avec le code 0xC0000409 ; `build.bat` retire désormais cet indicateur de l'exe (`pe_no_cfg.py`).
- **Lignes masquées dans le volet de gauche** (numéros de ligne non consécutifs, une partie du programme invisible jusqu'au redémarrage) : après le filtre « ≠ lignes modifiées seulement », un enregistrement, un rechargement ou une comparaison avec un autre fichier remettait à zéro l'état du filtre sans réafficher les lignes du programme en cours ; désactiver le filtre ne les réaffichait plus. Les lignes sont maintenant toujours réaffichées (même correction pour les lignes de remplissage de l'alignement).
- **Exe** : la compilation échouait sur un autre poste avec « No module named 'unicorn.unicorn_py3.arch.intel' » (unicorn 2.1 charge ce module à la demande, PyInstaller ne l'embarquait pas) : `main.spec` embarque désormais tous les sous-modules d'unicorn, et le menu Compilation vérifie au démarrage que l'émulateur fonctionne réellement.
- **Compilation série 80** : les anciens scripts qui copient les outils depuis un dossier UTIL disparu (`..\UTIL`, `..\..\..\UTIL`, `C:\V30_ROOT\MTC80\UTIL`) les prennent désormais dans `C:\V30_ROOT\UTIL` (indiqué dans le journal). MTC003 (GEN3.CSD) et MTC193 (193.CSD) compilent de nouveau ; leur HEX est identique à l'original, comme ceux de MTC046, MTC125 et MTC195. MTC185 ne diffère que par un mot non documenté en tête de programme et la somme de contrôle finale.

## 1.8.0 - 2026-10-26

### Nouveautés
- **Compilation sans DOSBox** : menu **Compilation > Compiler…** (Ctrl+F9) et bouton vert dans la barre d'outils. Les compilateurs d'origine de V30_root (MCO80, MCO86, MCO.EXE, PLM86, LINK86, LOC86, GENTAB, OH80, OH86…) sont exécutés tels quels par un émulateur DOS / RTCS-UDI intégré (modules `mtc_dosemu.py`, `mtc_toolchain.py`, `mtc_compile.py`). Le fichier .HEX produit est identique, octet par octet, à celui obtenu sous DOSBox (vérifié sur MTC125 en série 80, MTC377, 459, 500 et 352 en série 86, MTC503 et 510 en série 90).
- **Fenêtre Compiler** : dossier V30_root et série détectés automatiquement d'après l'emplacement du programme ; procédure au choix : script du dossier (`GENxxx.CSD` sous UDI, `COMPILE.BAT` / `GENxxx.BAT` sous DOS), compilation standard de la série ou commandes personnalisées (mémorisées par dossier) ; commandes visibles et modifiables ; journal en direct ; bandeau vert / rouge ; liste des erreurs avec double-clic pour aller à la ligne du programme ; bouton Arrêter. La fenêtre n'est pas bloquante : on peut corriger et relancer.
- Si le programme n'est pas enregistré, la fenêtre propose de l'enregistrer avant de compiler (le compilateur lit le fichier du disque).
- Programme situé hors de V30_root : son dossier est placé virtuellement dans `V30_root\mtcxx\appli`, les chemins relatifs des scripts restent valables.
- **Aide** : nouveau groupe « Compilation » de cinq pages : prise en main, choix de la procédure, commandes (modification, personnalisation, syntaxe par série, option graphique), environnement RTCS/UDI ou DOS, résultat et dépannage ; liens entre les pages ; Ctrl+F9 dans la liste des raccourcis.
- **Aide réorganisée** : sommaire en groupes thématiques (Prise en main, Lire et naviguer, Modifier et enregistrer, Analyser le programme, Imprimer et exporter, Compilation, Réglages et raccourcis, Comprendre le MTC) ; pages enrichies de sous-titres et de tableaux ; nouvelles pages « La barre d'outils », « La barre d'état et R255 », « Copies de secours », « Table des mnémoniques », « Relevé SA / R », « Plan du programme », « Dossier machine », « Fiche de tests » ; informations mises à jour (surveillance de 10 variables, six onglets de Paramètres, fiche de tests) ; raccourcis complétés.
- **Aide : nouvelle page « Option graphique (GEM) »** (groupe Compilation) : fichiers d'un GEM, chaîne de compilation de GEN352.CSD, écriture des écrans PL/M-86 (objets, types, couleurs, liens avec les R et L du programme), routines, création du GEM d'un nouveau programme, pièges fréquents.
- **Captures d'écran dans l'aide** : `make_help_images.py` (lanceur `captures_aide_MTC352.bat`) fait photographier l'application par elle-même ; les images sont placées dans le texte par des repères `<!--img:nom-->` (vues recadrées sur la zone décrite) ou, à défaut, en tête de page. Elles sont embarquées dans l'exe (`help_images`).
- **Auto-test** : test de la compilation (analyse du journal, procédures, exécution d'un programme DOS par l'émulateur) et ouverture de la fenêtre Compiler.

### Installation
- Nouvelle dépendance : `unicorn` (émulateur 8086) – `pip install -r requirements.txt`. Elle est embarquée dans l'exe par `main.spec`. Sans elle, le menu Compilation indique comment l'installer ; le reste du programme fonctionne normalement.

## 1.7.0 - 2026-10-24

### Nouveautés
- **Association des fichiers .mtc** : Paramètres > Fichiers > « Associer les fichiers .mtc à MTC Notepad » enregistre le programme comme application d'ouverture des `.mtc` (double-clic dans l'explorateur, icône du programme, « Ouvrir avec MTC Notepad »). L'association ne concerne que la session Windows de l'utilisateur et ne demande pas de droits d'administrateur ; le bouton « Dissocier » la retire. Si Windows conserve un choix antérieur (« Applications par défaut »), le programme ouvre ce panneau. Si le dossier du programme change (nouvelle version), l'association est réécrite automatiquement au démarrage quand l'ancien exécutable n'existe plus.

## 1.6.0 - 2026-10-23

### Nouveautés
- **Ouvrir par numéro** : Fichier > Ouvrir (Ctrl+O) propose de saisir un numéro de projet (ex. 415) ; le programme cherche le dossier MTC415 dans `J:\...\Autom\MTC\MTC80`, `MTC86` puis `MTC90` (modifiables dans Paramètres > Fichiers) et ouvre MTC415.mtc. Le bouton « Choisir… » garde la recherche classique ; la fenêtre peut être désactivée dans les paramètres.
- **Bouton Édition toujours affiché** : sur un fichier du réseau, il reste visible mais verrouillé ; un message explique pourquoi au clic.
- **Nouveau filigrane « notepad / FOR MTC »** en relief léger, avec un motif de grafcet (deux étapes et une transition) ; il s'adapte à la taille de la fenêtre.
- **Fenêtre Paramètres** : bouton « Appliquer » (applique les réglages sans fermer la fenêtre).

### Modifications
- **Fenêtre Paramètres réorganisée** : nouveaux onglets « Comparaison » et « Grafcets », aperçus (barre d'outils avec ou sans libellés, 10 couleurs de surveillance, condition de grafcet sur une ou plusieurs lignes) et infobulles sur les réglages moins évidents.
- **Nom de la fenêtre** : « MTC Notepad » (sans « Portable »).
- **Adresse de mise à jour par défaut** : `J:\DGBB\Methodes\Automatismes\Program\BDAutom\MTCNotepad` (l'ancienne adresse erronée enregistrée est remplacée automatiquement).

## 1.5.0 - 2026-10-23

### Nouveautés
- **Grafcets : divergence en OU** : toutes les transitions qui partent d'une même étape (suite et retours) sont dessinées côte à côte sous un trait de divergence, juste sous l'étape. La suite reste au centre, les retours sont placés à l'extérieur et emboîtés (pas de croisement avec la suite). Les retours sont toujours tracés (plus de renvois automatiques) et ceux qui vont vers une même étape se rejoignent dans un seul couloir par côté avant de remonter (couloirs équilibrés à gauche et à droite) ; pour une étape qui a une suite et des retours, les barres restent collées à l'étape (la suite va ensuite vers sa cible, les retours partent du côté opposé) ; les conditions se placent au plus près de leur barre. l'option « Renvois » reste disponible.

## 1.4.0 - 2026-10-22

### Nouveautés
- **Comparaison alignée** : des lignes de remplissage grisées (non écrites dans le fichier) alignent les lignes identiques des deux volets, y compris au défilement ; option dans les paramètres.
- **Compteur et filtre de comparaison** : « 3 / 12 » à côté des boutons ▲ ▼ ; bouton « ≠ » = n'afficher que les lignes modifiées (2 lignes de contexte), dans les deux volets.
- **Filigrane « MTC / BY SKF » en relief léger (3D)** au centre des éditeurs tant qu'aucun fichier n'est ouvert.
- **Notifications discrètes** en bas à droite (avec « Ouvrir le dossier ») pour l'enregistrement du fichier et les exports (PNG, PDF, Excel) ; option pour revenir aux boîtes de dialogue.
- **Barre d'outils** : option « texte sous les icônes » (libellés courts).
- **Grafcets** : la molette zoome sous le pointeur (Maj + molette = défilement) ; aperçu de l'ensemble en bas à droite avec la zone visible (clic / glisser pour se déplacer), masqué quand tout tient à l'écran.
- **Menu contextuel d'une variable** : « Surveiller / Ne plus surveiller ».
- **Surveillance de 10 variables** (au lieu de 3), chacune avec sa couleur, qui reste la même tant que la variable est surveillée.
- **Bouton « Rapport de modifications »** dans la barre d'outils, visible quand une modification est en cours ou qu'une autre version du projet est ouverte en comparaison.
- **Signets** : les boutons signet précédent / suivant apparaissent dans la barre d'outils dès qu'un signet est posé.
- **Comparaison** : boutons ▲ ▼ (modification précédente / suivante) à droite des onglets du volet Original.
- **Double-clic sur R255** (barre d'état) : va à la ligne de la révision.
- **Paramètres** : « Utiliser le dossier comme espace de travail » et « Afficher les espaces et tabulations » quittent le menu Affichage pour Édition > Paramètres (le raccourci Ctrl+Maj+W reste actif). Nouvelles options : conditions de passage des grafcets sur une seule ligne / affichées ou non, surlignage de la ligne correspondante, double-clic de surveillance, bouton « Envoyer vers V30_root ».
- **Grafcets : conditions de passage affichées** à côté de chaque transition (case « Conditions », cochée par défaut ; texte long abrégé, réceptivité complète dans la bulle). Elles figurent aussi dans les exports PNG / PDF.
- **Surlignage de la ligne correspondante** : quand l'Original est affiché ou qu'une comparaison est en cours, cliquer (ou se déplacer) sur une ligne surligne en jaune la ligne correspondante dans l'autre vue et la fait défiler au besoin.
- **Rapport de modifications = fiche de tests à imprimer** : original et modifié côte à côte (numéros de ligne, séquence concernée, case OK/NOK, zone de test), déclarations modifiées en dessous, cartouche (automate, version de référence, R255, date, testeur, visa). Boutons Imprimer, PDF (A4 paysage), Excel et « Autre version... ». Sans modification en cours, la version antérieure est demandée (dossier du fichier, où se trouvent les archives).
- **Envoyer vers V30_root** : après un enregistrement, si `C:\V30_root\mtc90|mtc80|mtc86\appli\<projet>` existe et que l'on ne travaille pas depuis ce dossier, un bouton apparaît dans la barre d'outils ; il remplace le `.mtc` du dossier par le projet en cours (confirmation avec les dates ; le bouton disparaît à la prochaine modification).
- **Surveillance de variables** : double-clic sur une variable = elle est colorée partout (3 onglets + volet Original) ; jusqu'à 3 variables simultanées, une couleur chacune (jaune, bleu-vert, violet) ; nouveau double-clic = retrait ; liste dans la barre d'état (clic = tout effacer) et Affichage > Effacer la surveillance.
- **Plan du programme à deux niveaux** : nouveau bouton « r » (Ctrl+Alt+B) pour un sous-titre `/ ----- Titre -----`, affiché sous le titre `/ ***** TITRE *****` (bouton R) qui le précède ; un repère de l'autre niveau est converti.
- **Menu Affichage** : les commandes présentes dans la barre d'outils (mode édition, plan, grafcets, mnémoniques, relevé, fractionnement, original) sont regroupées en tête du menu, dans l'ordre de la barre.
- **Historique des versions** (menu ?) : le fichier `CHANGELOG.md` livré contient maintenant l'historique complet 1.4.0 / 1.3.0 ; il est embarqué dans l'exe par `main.spec`.

### Modifications
- **Grafcets, style normalisé** : barres de transition fines (comme sur un grafcet papier), trait plus fin, numéros d'étape en police normale, condition collée à la barre, « =1 » affiché pour une transition sans condition, doubles traits de synchronisation plus marqués.
- **Grafcets : position des transitions** : chaque barre de transition est toujours posée juste sous l'étape qui la précède (ou sous la ligne de divergence), y compris pour les retours en arrière, dont la barre n'est plus au milieu du couloir de retour mais sur le départ, sous l'étape source.
- **Grafcets** : quand les conditions de passage sont affichées, les étiquettes de liens avec les autres grafcets (⇄, ↑ sur les barres) sont masquées ; elles réapparaissent si « Conditions » est décochée.
- **Grafcets** : placement des conditions de passage sans chevauchement (nouveau module `grafcet_place.py`) : chaque texte est posé à droite ou à gauche de sa barre, décalé et coupé plus étroitement si besoin, en évitant étapes, actions, traits et autres textes ; un pointillé le relie à sa barre quand il est éloigné.
- **Envoyer vers V30_root** : le bouton est affiché tant que le programme correspond à la version du disque (avant toute modification, et après enregistrement), et non plus seulement après un enregistrement.
- Les boutons de plan « R » et « r » ont la même couleur.
- L'onglet « Historique des modifications » devient « Historique ».
- **Plan du programme** : les entrées de section sont précédées d'un astérisque ; les sous-titres « r » sont en gris foncé et dans une police plus petite.
- **Bouton « Envoyer vers V30_root »** : icône de dossier (comme « Ouvrir V30_root ») dans une autre couleur (orange).
- **Fenêtre des grafcets** : boutons de la barre d'outils ajustés à leur texte ; volet des séquences à la largeur du texte le plus large, boutons plus compacts.
- **Utilisation depuis un emplacement réseau** : les réglages (`mtc_notepad.ini`), les copies de secours et le journal d'erreurs sont maintenant dans le dossier de chaque utilisateur (`%LOCALAPPDATA%\MTCNotepad`) et non plus à côté du programme. Plusieurs utilisateurs peuvent lancer le même exécutable placé sur le réseau sans écraser les réglages des autres. Le `.ini` d'une ancienne version placé à côté du programme est repris au premier lancement.
- **Copies de secours par fenêtre** : un fichier par fenêtre ; au démarrage, seules les copies laissées par une fenêtre qui s'est arrêtée brutalement sont proposées (jamais celles d'une fenêtre encore ouverte). Plusieurs instances peuvent donc tourner en même temps sans conflit.
- Le dossier utilisateur est `%LOCALAPPDATA%` (non itinérant) et le nom du poste figure dans le nom des copies de secours : un utilisateur connecté sur deux PC ne voit jamais les copies de l'autre poste.
- **Mise à jour** : le bouton « Ouvrir l'emplacement » tolère une adresse `url=` de `latest.txt` écrite `\\J:\...` (barre de trop devant la lettre de lecteur) ou relative au dossier de `latest.txt`, et ouvre le dossier même si l'archive n'y est pas.
- Le mode portable (données à côté de l'exe) est supprimé.

## 1.3.0 - 2026-10-22

### Nouveautés
- **Autocomplétion avec commentaires** : la liste propose « NOM – commentaire » (Entrée insère le nom seul) ; rien n'est proposé dans un commentaire ; Ctrl+Espace force la liste.
- **Fichier sur le réseau** (lecteur réseau comme J: ou chemin \\serveur\...) : le crayon disparaît, le fichier est consultable uniquement. C: et clés USB restent modifiables.
- **Icônes de la barre d'outils** redessinées : cadre fin de couleur sur fond blanc, pictogrammes vectoriels, crayon bicolore, lettre D (repère DECLARATIONS) et lettre R (repère de plan).
- **Fichier > Fermer** (Ctrl+W) : ferme le fichier en cours sans quitter le programme.
- **Plan du programme** : boutons dans la barre d'outils pour ouvrir le plan (liste) et pour créer un repère de plan (R, Ctrl+Maj+B) : un commentaire est mis en forme en `/ ***** TITRE *****`, ou un repère à compléter est inséré.
- **Table des mnémoniques** : les types (SA, L, R, BI, BO...) sont maintenant des boutons dans la colonne de gauche.
- **PDF des grafcets** : cartouche en bas de chaque page (automate, numéro du grafcet, déclaration, révision R255, date, page).
- **Aide en pages** (F1) : fenêtre non modale avec **sommaire à gauche** (deux groupes : « Utiliser MTC Notepad » et « Comprendre le MTC »), une page à la fois, fil d'Ariane, boutons Page précédente / suivante (Alt+←, Alt+→), recherche dans toutes les pages (les pages sans résultat disparaissent du sommaire, les occurrences sont surlignées, Entrée passe à l'occurrence suivante, Ctrl+F place le curseur dans la recherche).
- **Aide technique MTC** (FR + EN, 10 nouvelles sections après « Le langage MTC en bref ») : principe événementiel et file FIFO, variables actives/passives, séquences et lecture des grafcets, temporisations/registres/compteurs, déclarations et restricteurs, variables système, recettes classiques, « pourquoi ma condition ne se déclenche pas ? », signification des messages de la vérification, bonnes pratiques d'écriture.
- **Table des mnémoniques** (Affichage, Ctrl+Maj+M, bouton « M ») : toutes les variables déclarées triées par adresse, avec type, restricteurs, commentaire et nombre de lectures / écritures dans le programme ; variables jamais utilisées en gris, filtre, tri par colonne, double-clic vers la déclaration, export CSV pour Excel ; liste « Type » (SA, L, R, E, BI, BO...) pour n'afficher qu'un type de variable ; largeur des colonnes réglable et mémorisée ; colonnes centrées sauf les commentaires.
- **Références croisées** : la recherche d'occurrences indique le type d'usage de chaque résultat (déclaration, lue en condition, écrite par une action, lue dans une expression, commentaire), affiche le total par type et permet de filtrer sur un type. Bouton « Références » depuis la table des mnémoniques.
- **Clic droit** dans le code (annuler, couper/copier/coller, déclaration, références, surbrillance dans les grafcets, afficher le grafcet d'une séquence, signets) et dans les grafcets (aller à la ligne, surligner une variable, références, déclaration, copier ; fond : ajuster, exporter).
- **Signets** (Ctrl+F2, F2 / Maj+F2, clic dans la marge) et boutons **Annuler / Rétablir** dans la barre d'outils.
- **Récupération après arrêt brutal** : copie de secours toutes les minutes, restauration proposée au démarrage.
- **Table des mnémoniques** : adresses BI / BO libres intercalées en gris entre deux adresses déclarées.
- **Relevé des valeurs SA / R** (Affichage, Ctrl+Maj+R, bouton « SA ») : tableau « valeur relevée, variable, commentaires » de tous les SA et R déclarés, à remplir avant d'intervenir sur la machine ; export au format Excel (.xlsx, prêt à imprimer) ou copie directe vers Excel.
- **Plan du programme** (Affichage, Ctrl+Maj+O) : panneau à gauche listant séquences (avec nombre d'étapes), routines USER et sections ; un clic saute à la ligne, le plan suit les modifications.
- **Grafcets** : boutons de séquence à gauche de la fenêtre (◀ ▶ pour passer à la précédente / suivante) ; nouveau champ « Variable » qui surligne en orange, dans toutes les séquences, les transitions, actions et étapes utilisant une ou plusieurs variables (boutons des séquences concernées cerclés d'orange). Un clic sur une variable d'une action, sur une étape ou sur une barre de transition la surligne partout ; un second clic efface la surbrillance.
- **Édition > Rechercher / Remplacer** (Ctrl+H) : fenêtre non modale ; options « Variable entière » (SA1 ne touche ni SA11 ni SA1:0), « Ignorer les lignes de commentaire », portée onglet courant / tous les onglets ; Suivant, Remplacer, Tout remplacer (un seul Ctrl+Z par onglet).
- **Fichier > Imprimer** (Ctrl+P) et **Exporter en PDF** : texte vectoriel, numéros de ligne, commentaires en vert, cartouche (automate, R255, date, page).
- **Fichier > Dossier machine** : classeur Excel (Entrées-Sorties par carte avec adresses libres, Mnémoniques, Relevé SA-R) + PDF du programme + PDF des grafcets, en une fois.
- **Affichage > Rapport de modifications** : variables ajoutées / supprimées / modifiées, séquences touchées, changement de R255, par rapport à la version enregistrée ou au fichier comparé ; copie ou export Excel ; n'écrit rien dans l'historique.
- **Fichier > Ouvrir dans une nouvelle fenêtre** : second fichier dans une autre instance du programme (copie de secours propre à chaque fenêtre secondaire).
- **Taille et position de la fenêtre** mémorisées à la fermeture (état agrandi compris).
- **Contrôles de cohérence** (informations) : flag L jamais lu / jamais écrit, sortie jamais remise à zéro, temporisation jamais testée ; les flags E jamais lus ne sont plus signalés.
- **Auto-test** (`selftest.py`) lancé au début de `build.bat` : tests logiques (lecture/écriture, contrôles, grafcets, outils, remplacement, rapport, traductions) et test d'interface sans écran ; les fichiers `.mtc` placés dans un dossier `tests` sont aussi analysés. `SKIP_SELFTEST=1` pour l'ignorer.
- **Code découpé** : `ui_main.py` (3300 lignes) est réparti en `ui_main`, `ui_common`, `ui_widgets`, `ui_editor`, `ui_diff`, `ui_check`, `ui_files` et `ui_tools` (aucun changement de comportement).
- **Barre d'outils** : deux boutons ajoutés, « Afficher le fractionnement » et « Afficher l'original » (mêmes commandes que dans le menu Affichage, enfoncés quand actifs).
- **Petite croix ✕** au coin des onglets : ferme le fichier ouvert sans quitter l'application ; en comparaison, une seconde croix sur le volet du second fichier le ferme (retour à la version du disque).

### Modifications
- **Annuler / Rétablir** sont grisés quand ils n'ont plus d'effet (rien à annuler ou rétablir, ou mode lecture seule).
- **Titre de la fenêtre** : `dossier 1/dossier 2/fichier.mtc` (les deux dossiers qui contiennent le fichier) au lieu d'un seul.
- **Mise à jour** : emplacement par défaut `J:\DGBB\Methodes\Automatismes\Program\BDAutom\MTCNotpad` (modifiable dans Paramètres > Mises à jour).
- **Variables à positions** (`SA1:0`, `SA1:1`, `SA1:3`, `SM8:1`...) : prises en entier partout (déclaration, vérification, recherche, références, mnémoniques, infobulles, coloration, surbrillance dans les grafcets). `SA1` et `SA1:0` sont deux variables distinctes.
- **R255** : les formats `JJMMAA` et `JJMMAA.NNN` sont acceptés (la vérification ne signale plus `JJMMAA`). Archive de l'ancienne version : si R255 est `JJMMAA.NNN`, la valeur de R255 fait foi pour le nom (`Nom_JJMMAA.NNN.ext`, plus de double suffixe) et l'application prévient si cette archive existe déjà (remplacer / enregistrer sans archiver / annuler) ; avec `JJMMAA` seul, le compteur `.000`, `.001`… est conservé.
- **Fichier** : suppression du sous-menu « Réouvrir avec l'encodage ».
- Vérification du code, à partir du programme MTC446 : un texte collé après une expression sans tabulation (`R240=R174+400 POUR ...`) est signalé par un avertissement « commentaire sans tabulation ? » au lieu d'une erreur d'opérateur manquant ; une condition suivie de deux tabulations puis d'un texte (`cond TAB TAB commentaire`) n'est plus lue comme une action (plus de fausses variables non déclarées) ; « Routine inconnue » devient un avertissement et respecte la liste « Mots à ne jamais signaler ».
- La recherche d'occurrences ne respecte plus la casse par défaut (case décochée).
- Suppression de l'insertion du repère INITIALIZATION et de la ligne d'historique (et des réglages associés : initiales, modèle, format de date). Le repère DECLARATIONS reste disponible.
- Une erreur imprévue affiche maintenant un message (et est écrite dans mtc_notepad_erreur.log) au lieu de fermer l'application ; une séquence de grafcet en erreur n'empêche plus l'affichage des autres.
- Aide, traductions (français, anglais, suédois) et raccourcis mis à jour.
- **Infobulle des variables** : elle reste affichée tant que la souris reste sur la variable (au lieu de disparaître après quelques secondes) et disparaît quand on la quitte.
- **Table des mnémoniques** : lignes plus fines (plus de lignes visibles à l'écran).
