# PurCode - Documentation projet

Site du projet : [https://purcode.borrelly-betta.ts.net/](https://purcode.borrelly-betta.ts.net/)

Depuis ce site, tu peux télécharger directement l'exécutable de PurCode.

Télécharge `PurCode` executable linux : 
[Purcode Last Verison](https://gitlab.info.uqam.ca/furman.michel/inm5151/-/jobs/artifacts/main/download?job=build)

## 1) Présentation

PurCode est un mini éditeur Python basé sur Tkinter.

Fonctionnalités principales :

- édition multi-onglets
- numérotation de lignes
- coloration syntaxique Python
- auto-indentation
- auto-fermeture des paires : `()` `[]` `{}` `''` `""`
- terminal intégré par onglet (redimensionnable)
- recherche et remplacement
- actions d'édition classiques : undo, redo, cut, copy, paste, select all
- drag and drop de texte sélectionné
- exécution du fichier Python courant depuis l'interface
- renommage d'identifiants (snake_case, PascalCase, PEP8)
- personnalisation de l'interface (thème, couleurs)
- Scratch Pad et macros

## 2) Lancement en développement

Depuis le dossier du projet, avec le venv activé :

```bash
python main.py
```

## 3) Structure du workspace

- main.py : logique principale de l'application
- couleurs.json : palette de couleurs pour la personnalisation
- Thèmes/Azure-ttk-theme-main/ : thème Tk utilisé par l'application

## 4) Fonctionnalités détaillées

### 4.1 Onglets et fichiers

- nouvel onglet
- nouveau fichier (vide l'onglet courant)
- ouvrir, sauvegarder, sauvegarder sous
- fermeture d'onglet (y compris clic molette)
- demande de sauvegarde en cas de contenu modifié

### 4.2 Édition

- undo et redo
- couper, copier, coller
- sélectionner tout
- recherche
- remplacement

### 4.3 Aide à l'écriture

- auto-indentation :
  - ajoute une indentation après `:`
  - retire un niveau après certains mots-clés (`break`, `continue`, `return`, `pass`, `raise`)
- auto-fermeture des paires :
  - taper `(` donne `()` avec curseur au milieu
  - idem pour `[` `{` `'` `"`
  - si du texte est sélectionné, il est entouré

### 4.4 Terminal intégré

- un terminal par onglet
- historique des commandes (flèches haut/bas)
- gestion de `cd` dans le répertoire de l'onglet

### 4.5 Interface redimensionnable

- séparateur vertical entre éditeur (haut) et terminal (bas)
- redimensionnement à la souris via `PanedWindow`

### 4.6 Exécution de code

- lancement du script Python de l'onglet courant via le menu Run
- sortie affichée dans le terminal intégré de l'onglet

### 4.7 Renommage d'identifiants

- renommage des fonctions vers `snake_case`
- renommage des classes vers `PascalCase`
- renommage des variables vers `snake_case`
- action globale `Rename to PEP8` (fonctions, classes, variables)

### 4.8 Personnalisation

- changement de thème clair/sombre
- changement de couleur de fond
- changement de couleur du texte

### 4.9 Outils complémentaires

- `Go to Line`
- indentation et désindentation de région
- Scratch Pad (bloc-notes temporaire)
- macros personnalisées (création de boutons de raccourcis)

## 5) Build exécutable avec PyInstaller

### 5.1 Build Linux

```bash
pyinstaller --onefile --windowed --name PurCode --add-data "couleurs.json:." --add-data "Thèmes:Thèmes" --add-data "Raccourcis.json:." main.py
```

Exécutable généré : `dist/PurCode`

### 5.2 Build Windows

Le build Windows doit être lancé sur Windows 

```powershell
pyinstaller --onefile --windowed --name PurCode --add-data "couleurs.json;." --add-data "Thèmes;Thèmes" main.py
```

Exécutable généré : `dist\\PurCode.exe`

### 5.3 Pourquoi `resource_path` est nécessaire

En mode exécutable onefile, PyInstaller extrait les ressources dans un dossier temporaire.
Le code utilise donc une fonction `resource_path` dans `main.py` pour retrouver :

- `Thèmes/Azure-ttk-theme-main/azure.tcl`
- `couleurs.json`

Sans cette résolution, l'application ne trouve pas ses fichiers annexes en mode bundle.

## 6) Fichier `PurCode.spec`

`PurCode.spec` est le fichier de configuration de build PyInstaller.

Il est recommandé de le conserver pour des builds reproductibles :

```bash
pyinstaller PurCode.spec
```

## 7) Raccourcis clavier

- Ctrl+T: New Tab
- Ctrl+N: New File
- Ctrl+O: Open
- Ctrl+S: Save
- Ctrl+Shift+S: Save As
- Ctrl+W: Close tab
- Ctrl+Q: Quitter proprement (avec vérification des onglets modifiés)
- Ctrl+F: Search
- Ctrl+H: Replace
- Ctrl+G: Go to Line
- Ctrl+Z: Undo
- Ctrl+Y: Redo
- Ctrl+A: Select All
- Ctrl+]: Indent Region
- Ctrl+[: Dedent Region

## 8) Menus disponibles

- File : gestion des onglets/fichiers
- Edit : recherche, remplacement, macros, édition
- Format : indentation et renommage d'identifiants
- Run : exécution du code
- Options : Scratch Pad
- Personnalisation : thème, couleur de fond, couleur du texte

## 9) CI/CD GitLab

Le projet contient un pipeline GitLab dans `.gitlab-ci.yml` qui automatise la génération de l'exécutable.

Le site du projet permet aussi de récupérer directement la dernière version de PurCode.

Après chaque pipeline réussi :
1. aller dans **Compilation** → **Pipelines** | ou encore **Compilation** → **Atéfacts** 
3. Cliquer sur le dernier pipeline réussi
4. Cliquer sur l'onglet **Artifacts**
5. Télécharge `PurCode` executable linux : [Purcode Last Verison](https://gitlab.info.uqam.ca/furman.michel/inm5151/-/jobs/artifacts/main/download?job=build)


