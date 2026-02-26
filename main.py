from tkinter import *
from tkinter import filedialog, messagebox, ttk
from tkinter import TclError
import json

root = Tk()

root.tk.call('source', 'Thèmes/Azure-ttk-theme-main/azure.tcl')
root.tk.call('set_theme', 'light')
root.geometry("600x400")
root.title("Python Text Editor")

notebook = ttk.Notebook(root) #un widget Notebook, un conteneur capable de gérer des onglets
notebook.pack(expand=True, fill='both')

# On load un fichier json avec les couleurs qu'on veut utiliser
with open('couleurs.json', 'r') as file:
    colors = json.load(file)
json.dumps(colors)

text_widgets = [] # memoire qui stock la zone de texte pour chaque onglet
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
    filenames[current_index] = f.name  # mémorise le nom du fichier pour cet onglet
    f.close()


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

def theme_switch(theme):
    root.tk.call('set_theme', theme)

def open_theme_window():
    new_theme_window = Toplevel(root)
    new_theme_window.title("theme")
    new_theme_window.geometry("600x400")
    new_theme_window.resizable(False, False)

    button_light_theme = ttk.Button(new_theme_window, text="Thème blanc", command= lambda: theme_switch('light')).pack(pady=5)
    button_dark_theme = ttk.Button(new_theme_window, text="Thème sombre", command= lambda: theme_switch('dark')).pack(pady=5)


def background_color_switch(color):
    root.tk_setPalette(color)

def open_colors_window():
    new_theme_window = Toplevel(root)
    new_theme_window.title("background color")
    new_theme_window.geometry("600x400")
    new_theme_window.resizable(False, False)

    button_red = ttk.Button(new_theme_window, text="Rouge", command= lambda: background_color_switch('red')).pack(pady=5)
    button_blue = ttk.Button(new_theme_window, text="Bleu", command= lambda: background_color_switch('blue')).pack(pady=5)    


def text_color_switch(color):
    root.tk.call('set_text', color)

def open_text_colors_window():
    new_theme_window = Toplevel(root)
    new_theme_window.title("text color")
    new_theme_window.geometry("600x400")
    new_theme_window.resizable(False, False)

    button_red = ttk.Button(new_theme_window, text="Rouge", command= lambda: text_color_switch(colors["red"])).pack(pady=5)
    button_blue = ttk.Button(new_theme_window, text="Bleu", command= lambda: text_color_switch(colors["blue"])).pack(pady=5)
    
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
#editmenu.add_command(label="Undo", command=text.edit_undo)


menubar.add_cascade(label="Edit", menu=editmenu)

# ----- Menu Aide -----
helpmenu = Menu(menubar, tearoff=0)
helpmenu.add_command(label="About", command=showAbout)
# ajouter pour aller chercher Update, report un beug....

menubar.add_cascade(label="Help", menu=helpmenu)

# ----- Menu personalisation -----
persomenu = Menu(menubar, tearoff=0)
persomenu.add_command(label="theme", command=open_theme_window)
persomenu.add_command(label="background color", command=open_colors_window)
persomenu.add_command(label="text color", command=open_text_colors_window)

menubar.add_cascade(label="Personalisation", menu=persomenu)

root.config(menu=menubar)

# Crée le premier onglet par défaut
newTab()


root.mainloop()