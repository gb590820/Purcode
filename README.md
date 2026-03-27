# PurCode - Documentation projet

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

## 5) Build exécutable avec PyInstaller

### 5.1 Build Linux

```bash
pyinstaller --onefile --windowed --name PurCode --add-data "couleurs.json:." --add-data "Thèmes:Thèmes" main.py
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
- Ctrl+Z: Undo
- Ctrl+Y: Redo
- Ctrl+A: Select All

