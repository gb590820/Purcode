from tkinter import *
from tkinter import filedialog, messagebox, ttk




root = Tk()
root.geometry("600x400")
root.title("Python Text Editor")

notebook = ttk.Notebook(root) #un widget Notebook, un conteneur capable de gérer des onglets
notebook.pack(expand=True, fill='both')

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
#editmenu.add_command(label="Undo", command=text.edit_undo)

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