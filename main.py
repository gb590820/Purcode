from tkinter import *
from tkinter import filedialog, messagebox, ttk
from tkinter import TclError
from os.path import basename


from idlelib.colorizer import ColorDelegator
from idlelib.percolator import Percolator





root = Tk()
root.geometry("600x400")
root.title("Python Text Editor")

notebook = ttk.Notebook(root) #un widget Notebook, un conteneur capable de gérer des onglets
notebook.pack(expand=True, fill='both')

text_widgets = [] # memoire qui stock la zone de texte pour chaque onglet
filenames = []  # chaque onglet a son nom
# Garde en mémoire les Percolator déjà branchés (1 par widget Text)
syntax_percolators = {}


def get_current_tab():
    if not notebook.tabs():
        return None, None
    current_index = notebook.index(notebook.select())
    return current_index, text_widgets[current_index]


def update_tab_title(index):
    if index is None:
        return
    if filenames[index]:
        title = basename(filenames[index])
    else:
        title = f"Sans Nom {index+1}"
    notebook.tab(index, text=title)


def enable_syntax_highlighting(text_widget):
    """Active la coloration syntaxique IDLE sur un widget Text."""
    if text_widget in syntax_percolators:
        return  # Déjà activé pour ce Text, on évite un double branchement
    
    # 1) Percolator intercepte les insert/delete du widget Text.
    percolator = Percolator(text_widget)

    # 2) ColorDelegator analyse le texte Python (keyword, string, comment, ...).
    colorizer = ColorDelegator()
    # ColorDelegator marque une zone modifiée (tag TODO), puis recolore cette zone et son contexte syntaxique.

    # 3) Branche le colorizer dans la chaîne d'interception.
    #    quand on tape du texte (Text.insert) -> interception 
    percolator.insertfilter(colorizer) # colorizer deviens un filtre

    # 4) On mémorise le percolator pour cet onglet.
    syntax_percolators[text_widget] = percolator


def newTab():
    onglet = Frame(notebook)
    text = Text(onglet, undo=True, autoseparators=True, maxundo=-1)
    text.pack(expand=True, fill='both')
    notebook.add(onglet)
    text_widgets.append(text)
    filenames.append(None)  # pas de nom au debut
    update_tab_title(len(text_widgets)-1) # va lui mettre le nom en fonction de cette fonction
    notebook.select(onglet)

    # Active la coloration dès la création de l'onglet.
    # Donc pas besoin de boucle: chaque frappe sera interceptée automatiquement.
    enable_syntax_highlighting(text)

    # Active le glisser-déposer de sélection dans cet onglet.
    enable_drag_drop(text)


def newFile():
    current_index, current_text = get_current_tab()
    if current_text is None:
        return
    filenames[current_index] = None
    current_text.delete("1.0", END)
    update_tab_title(current_index)


def close_current_tab(tab_index=None):
    if tab_index is None:
        current_index, current_text = get_current_tab()  # recup position et le widget de texte
    else:
        current_index = tab_index
        if current_index < 0 or current_index >= len(text_widgets):
            return
        current_text = text_widgets[current_index]

    if current_text is None:
        return

    percolator = syntax_percolators.pop(current_text, None) # on enleve le texte du dico si existe pas none
    if percolator is not None:
        percolator.close()

    notebook.forget(current_index) # retire de l'UI
    text_widgets.pop(current_index) # supp de notre liste 
    filenames.pop(current_index) # supp le nom

    if not text_widgets:
        newTab() # si plus d'onglet on en ouvre un nouveau ( peu etre juste quitetr le logitiel)
        return

    for index in range(current_index, len(text_widgets)): # on parcours de l'onglet fermé à la fin
        update_tab_title(index)


def close_tab_middle_click(event):
    """Ferme l'onglet cliqué avec la molette."""
    try:
        tab_index = notebook.index(f"@{event.x},{event.y}") #  @ = coordonnées f-string Python : insérer des variables dans une chaîne.
    except TclError:
        return
    close_current_tab(tab_index)
    return "break"

def saveFile():
    current_index, current_text = get_current_tab()
    if current_text is None:
        return
    if filenames[current_index] is None:
        saveAs()
    else:
        try:
            t = current_text.get("1.0", END)
            with open(filenames[current_index], 'w', encoding='utf-8') as f:
                f.write(t)
            update_tab_title(current_index)
        except Exception as e:
            messagebox.showerror("Error", f"Could not save file: {e}")

def saveAs():
    current_index, current_text = get_current_tab()
    if current_text is None:
        return
    path = filedialog.asksaveasfilename(defaultextension='.py')
    if not path:
        return
    try:
        t = current_text.get("1.0", END)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(t)
        filenames[current_index] = path  # mémorise le nom pour cet onglet
        update_tab_title(current_index)
    except Exception as e:
        messagebox.showerror(title="Oops", message=f"Unable to save file: {e}")

def openFile():
    current_index, current_text = get_current_tab()
    if current_text is None:
        return
    path = filedialog.askopenfilename()
    if not path:
        return
    try:
        with open(path, 'r', encoding='utf-8') as f:
            t = f.read()
        current_text.delete("1.0", END)
        current_text.insert("1.0", t)
        filenames[current_index] = path  # mémorise le nom du fichier pour cet onglet
        update_tab_title(current_index)
    except Exception as e:
        messagebox.showerror("Error", f"Could not open file: {e}")


def showAbout():
    messagebox.showinfo("About", "Mini Python Text Editor\n By team 3")


def open_search_window():
    new_search_window = Toplevel(root)
    new_search_window.title("Search")
    new_search_window.geometry("600x400")
    new_search_window.resizable(False, False)

    Label(new_search_window, text="Texte à rechercher: ").pack(pady=10)

    texte_entree = Entry(new_search_window, width=50).pack(pady=5)

    button_rechercher = ttk.Button(new_search_window, text="Rechercher").pack(pady=5)
    button_fermer = ttk.Button(new_search_window, text="Fermer").pack(pady=5)


def open_replace_window():
    new_replace_window = Toplevel(root)
    new_replace_window.title("Replace")
    new_replace_window.geometry("600x400")
    new_replace_window.resizable(False, False)

    Label(new_replace_window, text="Texte à remplacer: ").pack(pady=10)
    entree_utilisateur = Entry(new_replace_window, width=50).pack(pady=5)
    Label(new_replace_window, text="Remplacé par: "). pack(pady=10)
    entree_utilisateur = Entry(new_replace_window, width=50).pack(pady=5)

    button_remplacer = ttk.Button(new_replace_window, text="Remplacer").pack(pady=5)
    button_fermer = ttk.Button(new_replace_window, text="Fermer").pack(pady=5)


def undo_action():
    _, current_text = get_current_tab()
    if current_text is None:
        return
    try:
        current_text.edit_undo()
    except TclError:
        pass


def redo_action():
    _, current_text = get_current_tab()
    if current_text is None:
        return
    try:
        current_text.edit_redo()
    except TclError:
        pass


def cut_action():
    _, current_text = get_current_tab()
    if current_text is not None:
        current_text.event_generate("<<Cut>>")


def copy_action():
    _, current_text = get_current_tab()
    if current_text is not None:
        current_text.event_generate("<<Copy>>")


def paste_action():
    _, current_text = get_current_tab()
    if current_text is not None:
        current_text.event_generate("<<Paste>>")


def select_all_action():
    _, current_text = get_current_tab()
    if current_text is None:
        return "break"
    current_text.tag_add("sel", "1.0", "end-1c")
    current_text.mark_set("insert", "1.0")
    current_text.see("insert")
    return "break"


def enable_drag_drop(text_widget):
    """Activer le glisser-déposer pour le texte sélectionné"""
    drag_data = {"dragging": False, "sel_start": None, "sel_end": None, "char_count": 0}
    
    def on_mouse_down(event):
        # Vérifier s'il y a du texte sélectionné
        try:
            sel_start = text_widget.index("sel.first")
            sel_end = text_widget.index("sel.last")
            # Obtenir la position du curseur
            cursor_index = text_widget.index(f"@{event.x},{event.y}")
            # Vérifier si le clic est dans la sélection
            if text_widget.compare(cursor_index, ">=", sel_start) and text_widget.compare(cursor_index, "<=", sel_end):
                drag_data["dragging"] = True
                drag_data["sel_start"] = sel_start
                drag_data["sel_end"] = sel_end
                # Stocker le nombre de caractères du texte sélectionné
                selected_text = text_widget.get(sel_start, sel_end)
                drag_data["char_count"] = len(selected_text)
        except TclError:
            # Aucune sélection
            drag_data["dragging"] = False
    
    def on_mouse_move(event):
        if drag_data["dragging"]:
            # Empêcher l'extension de la sélection de texte par défaut
            return "break"
    
    def on_mouse_release(event):
        if drag_data["dragging"]:
            try:
                sel_start = drag_data["sel_start"]
                sel_end = drag_data["sel_end"]
                char_count = drag_data["char_count"]
                
                # Essayer d'obtenir la position de dépôt
                try:
                    drop_index = text_widget.index(f"@{event.x},{event.y}")
                except TclError:
                    drop_index = text_widget.index(END)
                
                # Déplacer seulement si la position de dépôt est différente de la sélection
                if not (text_widget.compare(drop_index, ">=", sel_start) and text_widget.compare(drop_index, "<=", sel_end)):
                    # Obtenir le texte sélectionné
                    selected_text = text_widget.get(sel_start, sel_end)
                    
                    # Déterminer si le dépôt est après la sélection (ajustement nécessaire)
                    is_after = text_widget.compare(drop_index, ">", sel_end)
                    
                    # Supprimer le texte sélectionné
                    text_widget.delete(sel_start, sel_end)
                    
                    # Ajuster l'index de dépôt s'il était après le texte supprimé
                    if is_after:
                        drop_index = text_widget.index(f"{drop_index}-{char_count}c")
                    
                    # Insérer à la nouvelle position
                    text_widget.insert(drop_index, selected_text)
                    
                    # Sélectionner le texte déplacé
                    text_widget.tag_add("sel", drop_index, f"{drop_index}+{char_count}c")
            except TclError:
                pass
            finally:
                drag_data["dragging"] = False
        return "break"
    
    text_widget.bind("<Button-1>", on_mouse_down)
    text_widget.bind("<B1-Motion>", on_mouse_move)
    text_widget.bind("<ButtonRelease-1>", on_mouse_release)



def not_implemented(feature_name):
    messagebox.showinfo("Info", f"{feature_name} : bientôt disponible")


menubar = Menu(root)

# ----- File -----
filemenu = Menu(menubar, tearoff=0)
filemenu.add_command(label="New Tab", command=newTab, accelerator="Ctrl+T")
filemenu.add_command(label="New File", command=newFile, accelerator="Ctrl+N")
filemenu.add_command(label="Open...", command=openFile, accelerator="Ctrl+O")
#filemenu.add_command(label="Open Module...", command=lambda: not_implemented("Open Module"))
filemenu.add_command(label="Module Browser", command=lambda: not_implemented("Module Browser"))
#filemenu.add_command(label="Path Browser", command=lambda: not_implemented("Path Browser"))
filemenu.add_separator()
filemenu.add_command(label="Save", command=saveFile, accelerator="Ctrl+S")
filemenu.add_command(label="Save As...", command=saveAs, accelerator="Ctrl+Shift+S")
filemenu.add_separator()
filemenu.add_command(label="Close Window", command=close_current_tab, accelerator="Ctrl+W")
filemenu.add_command(label="Exit", command=root.quit, accelerator="Ctrl+Q")
menubar.add_cascade(label="File", menu=filemenu)

# ----- Edit -----
editmenu = Menu(menubar, tearoff=0)
editmenu.add_command(label="Undo", command=undo_action, accelerator="Ctrl+Z")
editmenu.add_command(label="Redo", command=redo_action, accelerator="Ctrl+Y")
editmenu.add_separator()
editmenu.add_command(label="Select All", command=select_all_action, accelerator="Ctrl+A")
editmenu.add_command(label="Cut", command=cut_action, accelerator="Ctrl+X")
editmenu.add_command(label="Copy", command=copy_action, accelerator="Ctrl+C")
editmenu.add_command(label="Paste", command=paste_action, accelerator="Ctrl+V")
editmenu.add_separator()
editmenu.add_command(label="Find...", command=open_search_window, accelerator="Ctrl+F")
editmenu.add_command(label="Replace...", command=open_replace_window, accelerator="Ctrl+H")
editmenu.add_command(label="Go to Line", command=lambda: not_implemented("Go to Line"))
#editmenu.add_command(label="Show Completions", command=lambda: not_implemented("Show Completions"))
#editmenu.add_command(label="Show Call Tip", command=lambda: not_implemented("Show Call Tip"))
menubar.add_cascade(label="Edit", menu=editmenu)

# ----- Format -----
formatmenu = Menu(menubar, tearoff=0)
formatmenu.add_command(label="Format Paragraph", command=lambda: not_implemented("Format Paragraph"))
formatmenu.add_command(label="Indent Region", command=lambda: not_implemented("Indent Region"))
formatmenu.add_command(label="Dedent Region", command=lambda: not_implemented("Dedent Region"))
formatmenu.add_command(label="Comment Out Region", command=lambda: not_implemented("Comment Out Region"))
formatmenu.add_command(label="Uncomment Region", command=lambda: not_implemented("Uncomment Region"))
menubar.add_cascade(label="Format", menu=formatmenu)

# ----- Run -----
runmenu = Menu(menubar, tearoff=0)
runmenu.add_command(label="Run Module", command=lambda: not_implemented("Run Module"))
#runmenu.add_command(label="Check Module", command=lambda: not_implemented("Check Module"))
#runmenu.add_command(label="Python Shell", command=lambda: not_implemented("Python Shell"))
menubar.add_cascade(label="Run", menu=runmenu)

# ----- Options -----
optionsmenu = Menu(menubar, tearoff=0)
optionsmenu.add_command(label="Configure editeur", command=lambda: not_implemented("Configure editeur"))
optionsmenu.add_command(label="Show Line Numbers", command=lambda: not_implemented("Show Line Numbers"))
menubar.add_cascade(label="Options", menu=optionsmenu)

# ----- Window -----
windowmenu = Menu(menubar, tearoff=0)
windowmenu.add_command(label="No window actions yet", state="disabled")
menubar.add_cascade(label="Window", menu=windowmenu)

# ----- Help -----
helpmenu = Menu(menubar, tearoff=0)
helpmenu.add_command(label="About", command=showAbout)
helpmenu.add_command(label="Python Docs", command=lambda: not_implemented("Python Docs"))
menubar.add_cascade(label="Help", menu=helpmenu)



root.config(menu=menubar)


notebook.bind("<Button-2>", close_tab_middle_click) # boutton 2 c'est le clique molette 

#Gestion des raccourcis claviers

root.bind("<Control-t>", lambda event: newTab())
root.bind("<Control-n>", lambda event: newFile())
root.bind("<Control-s>", lambda event: saveFile())
root.bind("<Control-S>", lambda event: saveAs())
root.bind("<Control-o>", lambda event: openFile())
root.bind("<Control-f>", lambda event: open_search_window())
root.bind("<Control-h>", lambda event: open_replace_window())
root.bind("<Control-z>", lambda event: undo_action())
root.bind("<Control-y>", lambda event: redo_action())
root.bind("<Control-a>", lambda event: select_all_action())
root.bind("<Control-w>", lambda event: close_current_tab())
root.bind("<Control-q>", lambda event: root.quit())

# Crée le premier onglet par défaut
newTab()


root.mainloop()