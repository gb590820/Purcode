from tkinter import *
from tkinter import filedialog, messagebox, ttk
from tkinter import TclError


root = Tk()
root.geometry("600x400")
root.title("Python Text Editor")

# un widget Notebook, un conteneur capable de gérer des onglets
notebook = ttk.Notebook(root)
notebook.pack(expand=True, fill='both')

text_widgets = []  # memoire qui stock la zone de texte pour chaque onglet
filenames = []  # chaque onglet a son nom


def newTab():
    onglet = Frame(notebook)
    text = Text(onglet)
    text.pack(expand=True, fill='both')
    notebook.add(onglet, text=f"Sans Nom {len(text_widgets)+1}")
    text_widgets.append(text)
    filenames.append(None)  # pas de nom au debut
    notebook.select(onglet)
    enable_drag_drop(text)


def newFile():
    current_index = notebook.index(notebook.select())
    current_text = text_widgets[current_index]
    filenames[current_index] = None
    current_text.delete("1.0", END)


def saveFile():
    current_index = notebook.index(notebook.select())
    current_text = text_widgets[current_index]
    if filenames[current_index] is None:
        saveAs()
    else:
        try:
            t = current_text.get("1.0", END)
            with open(filenames[current_index], 'w') as f:
                f.write(t)
        except Exception as e:
            messagebox.showerror("Error", f"Could not save file: {e}")


def saveAs():
    current_index = notebook.index(notebook.select())
    current_text = text_widgets[current_index]
    f = filedialog.asksaveasfile(mode='w', defaultextension='.txt')
    if f is None:
        return
    t = current_text.get("1.0", END)
    try:
        f.write(t.rstrip())
        filenames[current_index] = f.name  # mémorise le nom pour cet onglet
        f.close()
    except:
        messagebox.showerror(title="Oops", message="Unable to save file")


def openFile():
    current_index = notebook.index(notebook.select())
    current_text = text_widgets[current_index]
    f = filedialog.askopenfile(mode='r')
    if f is None:
        return
    t = f.read()
    current_text.delete("1.0", END)
    current_text.insert("1.0", t)
    # mémorise le nom du fichier pour cet onglet
    filenames[current_index] = f.name
    f.close()


def showAbout():
    messagebox.showinfo("About", "Mini Python Text Editor\n By team 3")


def open_search_window():
    new_search_window = Toplevel(root)
    new_search_window.title("Search")
    new_search_window.geometry("300x200")
    new_search_window.resizable(False, False)

    Label(new_search_window, text="Texte à rechercher: ").pack(pady=10)

    texte_entree = Entry(new_search_window, width=35)
    texte_entree.pack(pady=5)

    def close_search():
        text_widget = get_current_text_widget()
        if text_widget:
            text_widget.tag_remove("highlight", "1.0", END)
        new_search_window.destroy()
        
    new_search_window.protocol("WM_DELETE_WINDOW", close_search)
        
    button_rechercher = ttk.Button(
        new_search_window, text="Rechercher", command=lambda: search_text(texte_entree.get())).pack(pady=5)
    button_fermer = ttk.Button(new_search_window, text="Fermer",
                               command=close_search).pack(pady=5)


def open_replace_window():
    new_replace_window = Toplevel(root)
    new_replace_window.title("Replace")
    new_replace_window.geometry("300x250")
    new_replace_window.resizable(False, False)

    Label(new_replace_window, text="Texte à remplacer: ").pack(pady=10)
    entree_utilisateur_recherche = Entry(new_replace_window, width=35)
    entree_utilisateur_recherche.pack(pady=5)
    Label(new_replace_window, text="Remplacé par: "). pack(pady=10)
    entree_utilisateur_remplacer = Entry(new_replace_window, width=35)
    entree_utilisateur_remplacer.pack(pady=5)

    button_remplacer = ttk.Button(
        new_replace_window, text="Remplacer", command=lambda: replace_text(entree_utilisateur_recherche.get(), entree_utilisateur_remplacer.get())).pack(pady=5)
    button_fermer = ttk.Button(new_replace_window, text="Fermer",
                               command=lambda: new_replace_window.destroy()).pack(pady=5)


def get_current_text_widget():
    selected_tab_id = notebook.select()
    selected_frame = notebook.nametowidget(selected_tab_id)

    for child in selected_frame.winfo_children():
        if isinstance(child, Text):
            return child


def search_text(pattern):
    text_widget = get_current_text_widget()

    text_widget.tag_remove("highlight", "1.0", END)

    start = "1.0"
    while True:
        pos = text_widget.search(pattern, start, stopindex=END)
        if not pos:
            break

        end = f"{pos}+{len(pattern)}c"
        text_widget.tag_add("highlight", pos, end)
        start = end

    text_widget.tag_config("highlight", background="cyan")


def replace_text(pattern, replacement):
    text_widget = get_current_text_widget()

    if not text_widget or not pattern:
        return

    start = "1.0"

    while True:
        pos = text_widget.search(pattern, start, stopindex=END)
        if not pos:
            break

        end = f"{pos}+{len(pattern)}c"
        text_widget.delete(pos, end)

        text_widget.insert(pos, replacement)

        start = f"{pos}+{len(replacement)}c"


def enable_drag_drop(text_widget):
    """Activer le glisser-déposer pour le texte sélectionné"""
    drag_data = {"dragging": False, "sel_start": None,
                 "sel_end": None, "char_count": 0}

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
                        drop_index = text_widget.index(
                            f"{drop_index}-{char_count}c")

                    # Insérer à la nouvelle position
                    text_widget.insert(drop_index, selected_text)

                    # Sélectionner le texte déplacé
                    text_widget.tag_add("sel", drop_index,
                                        f"{drop_index}+{char_count}c")
            except TclError:
                pass
            finally:
                drag_data["dragging"] = False
        return "break"

    text_widget.bind("<Button-1>", on_mouse_down)
    text_widget.bind("<B1-Motion>", on_mouse_move)
    text_widget.bind("<ButtonRelease-1>", on_mouse_release)


# Menu simple
menubar = Menu(root)

# ----- Menu Fichier -----
filemenu = Menu(menubar, tearoff=0)
filemenu.add_command(label="New Tab", command=newTab)
filemenu.add_command(label="New", command=newFile)
filemenu.add_command(label="Open", command=openFile)
filemenu.add_command(label="Save", command=saveFile)
filemenu.add_command(label="Save As", command=saveAs)
filemenu.add_separator()
filemenu.add_command(label="Quit", command=root.quit)
menubar.add_cascade(label="File", menu=filemenu)


# ----- Menu édition -----
editmenu = Menu(menubar, tearoff=0)
editmenu.add_command(label="Search", command=open_search_window)
editmenu.add_command(label="Replace", command=open_replace_window)
# editmenu.add_command(label="Undo", command=text.edit_undo)

menubar.add_cascade(label="Edit", menu=editmenu)

# ----- Menu Aide -----
helpmenu = Menu(menubar, tearoff=0)
helpmenu.add_command(label="About", command=showAbout)
# ajouter pour aller chercher Update, report un beug....

menubar.add_cascade(label="Help", menu=helpmenu)


root.config(menu=menubar)

# Crée le premier onglet par défaut
newTab()


root.mainloop()
