# PurCode - Documentation Projet

## 1) Presentation

PurCode est un mini editeur Python base sur Tkinter.

L'application fournit:

- edition multi-onglets
- numerotation de lignes
- coloration syntaxique Python 
- auto-indentation 
- auto-fermeture des paires `() [] {} '' ""`
- terminal integre par onglet (redimentionsable)
- recherche/remplacement
- actions classiques (undo/redo/cut/copy/paste/select all)


## 2) Lancer le projet

Depuis le dossier du projet:
avec le venv active:

```bash
python main.py
```


## 3) Structure du workspace

- `main.py`: logique de l'application
- `couleurs.json`: couleurs utilises pour options de personnalisation
- `Thèmes/Azure-ttk-theme-main/`: theme Tk utilise par l'app
- `test/`: repertoire de tests (


## 4) Fonctionnalites principales

### 4.1 Onglets et fichiers

- nouvel onglet
- nouveau fichier (vider l'onglet courant)
- ouvrir, sauvegarder, sauvegarder sous
- fermeture d'onglet (y compris clic molette)
- demande de sauvegarde si contenu modifie

### 4.2 Edition

- undo/redo
- couper/copier/coller
- selectionner tout
- recherche
- remplacement

### 4.3 Aide a l'ecriture

- auto-indentation s
	- ajoute une indentation apres `:`
	- retire un niveau apres certains mots cle (`break`, `continue`, `return`, `pass`, `raise`)
- auto-fermeture des paires
	- taper `(` donne `()` avec curseur au milieu
	- idem pour `[` `{` `'` `"`
	- si du texte est selectionne, il est entoure

### 4.4 Terminal integre

- un terminal par onglet
- historique des commandes (fleches haut/bas)

### 4.5 Interface redimensionnable

- separateur vertical entre editeur (haut) et terminal (bas)
- redimensionnement a la souris via `PanedWindow`


## 5) Architecture UI actuelle

Dans chaque onglet (`newTab()`), la structure est:

```text
onglet (Frame, grid)
	row 0, col 0 -> split_view (PanedWindow vertical)

split_view (2 panneaux)
	panneau haut  -> editor_container
	panneau bas   -> terminal_container

editor_container (grid)
	row 0, col 0 -> line_numbers
	row 0, col 1 -> text (zone d'edition)
	row 0, col 2 -> scrollbar editeur

terminal_container (grid)
	row 0, col 0 -> terminal
	row 0, col 1 -> scrollbar terminal
```

Details de mise en page importants:

- `grid_rowconfigure(..., weight=1)` et `grid_columnconfigure(..., weight=1)` rendent les zones extensibles
- `split_view.add(..., minsize=...)` fixe une taille minimale pour chaque panneau



## 6) Raccourcis clavier

- `Ctrl+T`: New Tab
- `Ctrl+N`: New File
- `Ctrl+O`: Open
- `Ctrl+S`: Save
- `Ctrl+Shift+S`: Save As
- `Ctrl+W`: Close tab
- `Ctrl+Q`: Quitter proprement (avec gestion des fichiers modifies)
- `Ctrl+F`: Search
- `Ctrl+H`: Replace
- `Ctrl+Z`: Undo
- `Ctrl+Y`: Redo
- `Ctrl+A`: Select All


## 8) grosses fonctionalités  

- coloration syntaxique via `ColorDelegator` + `Percolator`
- drag and drop de texte selectionne dans le widget d'edition


## 9) Pistes d'amelioration

- ajouter l'execution du fichier Python courant (Run Module reel)
- completions et navigation 
- sauvegarde/restauration de session onglets

