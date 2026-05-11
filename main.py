from idlelib.percolator import Percolator
from idlelib.colorizer import ColorDelegator
import re
from tkinter import *
from tkinter import filedialog, messagebox, simpledialog, ttk
from tkinter import TclError
import tkinter.font as tkfont
import json
from os.path import basename
import subprocess
import threading
import os
import sys
import tkinter as tk
import webbrowser
import keyword
import shutil


# limiter les curseurs trop grands sous Linux/X11.
os.environ.setdefault("XCURSOR_SIZE", "24")

version = "v0.3.0"


def resource_path(relative_path):
    """resoud le chemin de la ressource utile le PyInstaller onefile. continue de fonctionner pour le dev mode """
    base_path = getattr(sys, "_MEIPASS", os.path.abspath(
        "."))  # si PyInstaller alors le _MEIPASS : dossier temporaire sinon dossier acctuel
    return os.path.join(base_path, relative_path)


def get_python_executable():
    """Retourne l'interpreteur Python a utiliser pour lancer les scripts."""
    if getattr(sys, "frozen", False):
        for candidate in (
            shutil.which("python3"),
            shutil.which("python"),
            getattr(sys, "_base_executable", None),
        ):
            if candidate:
                return candidate
        return sys.executable
    return sys.executable


with open(resource_path('Raccourcis.json'), 'r', encoding='utf-8') as f:
    raccourcis_json = json.load(f)

raccourcis = {}

root = Tk()

# Empêche les doubles appels de destruction Tk.
_app_destroyed = False

root.tk.call('source', resource_path('Thèmes/Azure-ttk-theme-main/azure.tcl'))
root.tk.call('set_theme', 'light')
root.geometry("600x400")
root.title("PurCode")


def on_select_completion(event):
    global suggestions_list
    index = suggestions_list.nearest(event.y)
    chosen = suggestions_list.get(index)
    hide_completion()

    index_text, text = get_current_tab()
    cursor = text.index(tk.INSERT)

    line, col = map(int, cursor.split("."))
    line_text = text.get(f"{line}.0", f"{line}.{col}")
    current_word = line_text.split()[-1] if line_text.split() else ""

    start = f"{line}.{col - len(current_word)}"
    text.delete(start, tk.INSERT)
    text.insert(tk.INSERT, chosen)

    text.focus_set()
    return "break"


global suggestions_list
suggestions_list = tk.Listbox(root, height=6, takefocus=0)
suggestions_list.bind("<Button-1>", on_select_completion)


def create_widget(parent, widget_type, **options):
    return widget_type(parent, **options)


def safe_destroy_root():
    """Detruit la fenetre principale une seule fois """
    global _app_destroyed
    if _app_destroyed:
        return
    _app_destroyed = True
    try:
        root.destroy()
    except TclError:
        pass


button_frame = create_widget(
    root, tk.Frame,
    bg='grey', bd=3, cursor='hand2',
    height=30, width=200,
    highlightcolor='red',
    highlightbackground='black',
    highlightthickness=2,
    relief=tk.RAISED,

)

button_frame.pack(expand=True, fill='both')


# un widget Notebook, un conteneur capable de gérer des onglets
notebook = ttk.Notebook(root)
notebook.pack(expand=True, fill='both')

# On load un fichier json avec les couleurs qu'on veut utiliser
with open(resource_path('couleurs.json'), 'r', encoding='utf-8') as file:
    colors = json.load(file)
json.dumps(colors)

text_widgets = []  # memoire qui stock la zone de texte pour chaque onglet
filenames = []  # chaque onglet a son nom
# Garde en mémoire les Percolator déjà branchés (1 par widget Text)
syntax_percolators = {}
# Associe chaque widget Text a sa colonne de numeros de lignes
line_number_widgets = {}
# Associe chaque widget Text a sa colonne terminal
terminal_widgets = {}
# Associe chaque widget Text à son répertoire de travail courant
working_directories = {}

current_background = ""


INDENT_WIDTH = 4  # espace indentation

# Debounce timers for indent guides (one per text widget)
_guide_timers = {}


def update_indent_guides(text_widget):
    """Tag the first character of each indent level in leading whitespace.
    The tag background creates a vertical stripe effect similar to VS Code indent guides."""
    text_widget.tag_remove("indent_guide", "1.0", END)
    total_lines = int(text_widget.index("end-1c").split(".")[0])
    for line_num in range(1, total_lines + 1):
        line_text = text_widget.get(f"{line_num}.0", f"{line_num}.end")
        col = 0
        space_run = 0
        for ch in line_text:
            if ch == "\t":
                text_widget.tag_add("indent_guide",
                                    f"{line_num}.{col}", f"{line_num}.{col + 1}")
                col += 1
                space_run = 0
            elif ch == " ":
                if space_run % INDENT_WIDTH == 0:  # first space of each group
                    text_widget.tag_add("indent_guide",
                                        f"{line_num}.{col}", f"{line_num}.{col + 1}")
                col += 1
                space_run += 1
            else:
                break
    text_widget.tag_lower("indent_guide")


def schedule_indent_guides(text_widget):
    """Debounced call to update_indent_guides (150 ms after last event)."""
    if text_widget in _guide_timers:
        root.after_cancel(_guide_timers[text_widget])
    _guide_timers[text_widget] = root.after(
        150, lambda: update_indent_guides(text_widget))


def get_current_tab():
    current_tab_id = notebook.select()
    if not current_tab_id:
        return None, None
    
    try:
        index = notebook.index(current_tab_id)
        return index, text_widgets[index]
    except:
        return None, None
    # if not notebook.tabs():
    #     return None, None
    # current_index = notebook.index(notebook.select())
    # return current_index, text_widgets[current_index]


def update_tab_title(index):
    if index is None:
        return
    if filenames[index]:
        title = basename(filenames[index])
    else:
        title = f"Sans Nom {index+1}"
    notebook.tab(index, text=title) 

def remove_background(text_widget, colorizer):
    current_bg = text_widget.cget("background")

    for tag_name in colorizer.tagdefs:
        colorizer.tagdefs[tag_name]["background"] = current_bg


def enable_syntax_highlighting(text_widget):
    """Active la coloration syntaxique IDLE sur un widget Text."""
    if text_widget in syntax_percolators:
        return  # Déjà activé pour ce Text, on évite un double branchement

    # 1) Percolator intercepte les insert/delete du widget Text.
    percolator = Percolator(text_widget)

    # 2) ColorDelegator analyse le texte Python (keyword, string, comment, ...).
    colorizer = ColorDelegator()
    # ColorDelegator marque une zone modifiée (tag TODO), puis recolore cette zone et son contexte syntaxique.

    # On retire le fond par défaut pour le remplacer par celui appliqué par le thème
    remove_background(text_widget, colorizer)

    # 3) Branche le colorizer dans la chaîne d'interception.
    #    quand on tape du texte (Text.insert) -> interception
    percolator.insertfilter(colorizer)  # colorizer deviens un filtre

    # 4) On mémorise le percolator pour cet onglet.
    syntax_percolators[text_widget] = percolator


def disable_syntax_highlighting():
    """desactive la coloration syntaxique IDLE sur un widget Text."""
    for text in syntax_percolators:
        syntax_percolators[text].close()
    syntax_percolators.clear()


def update_line_numbers(text_widget):
    """Rafraichit la numerotation des lignes du widget Text associe."""
    line_numbers = line_number_widgets.get(text_widget)
    if line_numbers is None:
        return

    last_index = text_widget.index("end-1c")   # ex: "12.5"
    line_str, _col_str = last_index.split(".")
    total_lines = int(line_str)

    numbers = "\n".join(str(i) for i in range(1, total_lines + 1))

    line_numbers.configure(state="normal")  # mis en mode editable
    line_numbers.delete("1.0", END)  # supprime tout le contenu
    line_numbers.insert("1.0", numbers)  # insere le nouveau contenu
    line_numbers.configure(state="disabled")  # verouille

    # Ajuste la largeur automatiquement quand le nombre de lignes grandit.
    line_numbers.configure(width=max(2, len(str(total_lines))) + 1)

    # re-syncroniser le scroll
    # tuple (pos haut vivible, pos bas visible)
    first_visible, _ = text_widget.yview()
    # deplace les numero au meme niveau
    line_numbers.yview_moveto(first_visible)


def update_terminal_prompt(text_widget):
    """Update the terminal prompt with file name and directory."""
    terminal = terminal_widgets.get(text_widget)
    if terminal is None:
        return

    # Trouver l'indice de l'onglet courant
    current_index, current_text = get_current_tab()
    if current_text != text_widget:
        return

    # Obtenir la dernière ligne pour remplacer le prompt
    last_line = terminal.get("end-2c linestart", END)
    if last_line.strip():  # Seulement s'il y a du contenu
        # Trouver et remplacer le prompt sur la dernière ligne
        line_start = terminal.index("end-2c linestart")
        line_end = terminal.index("end-1c")

        # Obtenir l'ancien prompt et extraire juste la partie commande
        old_content = terminal.get(line_start, line_end)

        # Generate new prompt
        if filenames[current_index]:
            file_path = filenames[current_index]
            new_prompt = f"$ {file_path} "
        else:
            new_prompt = f"$ {os.getcwd()} "

        # Remplacer l'ancien prompt par le nouveau
        if "$ " in old_content:
            parts = old_content.split("$ ", 1)
            if len(parts) > 1:
                command = parts[-1]
                terminal.delete(line_start, line_end)
                terminal.insert(line_start, new_prompt + command)


def auto_indent_on_return(event):

    text_widget = event.widget  # recupere la zone de texte courante

    # position debut de la ligne courante (insert -> curseur | linestart -> debut ligne)
    line_start = text_widget.index("insert linestart")
    # de debut de ligne à fin : c'est  la ligne avant le saut de ligne
    line_before_cursor = text_widget.get(line_start, "insert")

    # Reprend l'indentation actuelle (espaces/tabs en debut de ligne).
    current_indent = ""
    for char in line_before_cursor:
        if char in (" ", "\t"):
            current_indent += char
        else:
            break  # si on tombe sur une chaine complete (debut du vrai code)

    ligne_clean_esp = line_before_cursor.strip()
    next_indent = current_indent

    # Si la ligne courante termine logiquement un bloc, on retire 1 niveau.
    dedent_keywords = {"break", "continue", "return", "pass", "raise"}
    premier_mot = ligne_clean_esp.split()[0] if ligne_clean_esp else ""

    if premier_mot in dedent_keywords:
        if next_indent.endswith("\t"):
            next_indent = next_indent[:-1]
        elif next_indent.endswith(" " * INDENT_WIDTH):
            next_indent = next_indent[:-INDENT_WIDTH]

    # Si la ligne ouvre un bloc (:) on ajoute 1 indent.
    if ligne_clean_esp.endswith(":"):
        next_indent += "\t"

    text_widget.insert("insert", "\n" + next_indent)
    return "break"


def enable_auto_close_pairs(text_widget):
    """Ferme automatiquement (), [], {}, '' et \"\" dans l'editeur."""
    pairs = {
        "(": ")",
        "[": "]",
        "{": "}",
        "'": "'",
        '"': '"',
    }

    def on_keypress(event):  # appelé a chaque touche préssé
        ouverture = event.char  # caractere frappe
        if ouverture not in pairs:
            return None

        fermeture = pairs[ouverture]

        # Si du texte est selectionne -> on l'entoure avec la paire.
        try:  # on esseye de lire une selection si elle existe
            sel_start = text_widget.index("sel.first")
            sel_end = text_widget.index("sel.last")
            selected_text = text_widget.get(sel_start, sel_end)
            text_widget.delete(sel_start, sel_end)  # on supprime la selection
            # on recréer le texte avec ouverture et fermeture
            text_widget.insert(sel_start, ouverture +
                               selected_text + fermeture)
            # positionner curseur à la fin (+2 -> les nouveau caracteres integre)
            text_widget.mark_set(
                "insert", f"{sel_start}+{len(selected_text) + 2}c")
        except TclError:
            # Sinon : inserer ouverture fermeture
            text_widget.insert("insert", ouverture + fermeture)
            # reculer le curseur d'un pour aller au millieur
            text_widget.mark_set("insert", "insert-1c")

        return "break"  # bloquer l'insertion du caractere par defaut

    text_widget.bind("<KeyPress>", on_keypress, add="+")


def newTab():
    onglet = Frame(notebook)

# onglet -> conteneur Tikinter(Frame) : on place à l'interieur avec grid
#   dans onget à row 0, col 0 --> split_view (PanedWindow vertical)

    # Separation verticale redimensionnable a la souris
    onglet.grid_rowconfigure(0, weight=1)
    onglet.grid_columnconfigure(0, weight=1)

    split_view = PanedWindow(
        onglet, orient=VERTICAL, sashrelief=RAISED, sashwidth=8)  # separateur vertical
    split_view.grid(row=0, column=0, sticky="nsew")  # place le separateur

    editor_container = Frame(split_view)
    terminal_container = Frame(split_view)

    # rendre les deux zones extensibles ( si on grandit la fenetre de l'app)
    editor_container.grid_rowconfigure(0, weight=1)
    editor_container.grid_columnconfigure(1, weight=1)

    terminal_container.grid_rowconfigure(0, weight=1)
    terminal_container.grid_columnconfigure(0, weight=1)

    # ajoute cette zone dans le panelWindow
    split_view.add(editor_container, minsize=120)
    split_view.add(terminal_container, minsize=90)

    line_numbers = Text(  # création du widget pour les num de ligne
        editor_container,  # créer dans la zone editeur
        width=4,
        padx=4,
        takefocus=0,
        bd=0,
        background="#f0f0f0",
        foreground="#666666",
        state="disabled",  # lecture seule
    )

    # placer vertical (nord-Sud) a 0 0
    line_numbers.grid(row=0, column=0, sticky="ns")

    text = Text(editor_container, undo=True, autoseparators=False,  # on gere nous meme les bloc pour pas interferer avec le colorateur syntaxique
                maxundo=-1)  # la zone d'edition d'un onglet

    # Affiche une tabulation comme 4 espaces dans ce widget.
    text_font = tkfont.Font(font=text.cget("font"))  # créer un objet font
    # calcule la taille en pixel d'une indentation puis donne cette taille à \t
    text.configure(tabs=(text_font.measure(" " * INDENT_WIDTH),))

    # placer zone de texte dans colonne 1
    text.grid(row=0, column=1, sticky="nsew")

    # Indent guide tag : subtle background stripe at each indent level boundary
    text.tag_configure("indent_guide", background="#dde3f0")

    # tag qui permet de savoir quel widget choisir
    text.is_text = True

    # Terminal
    terminal = Text(terminal_container, background='black', foreground='white', font=(
        'Courier', 10), insertbackground='white')
    terminal.grid(row=0, column=0, sticky="nsew")

    # Configurer les couleurs du terminal avec des étiquettes
    terminal.tag_config("prompt", foreground="#00ff00")  # Green for prompts
    terminal.tag_config("output", foreground="white")    # White for output

    scrollbar = ttk.Scrollbar(
        editor_container, orient="vertical")  # créer la scoll-barr
    scrollbar.grid(row=0, column=2, sticky="ns")  # la positionne

    terminal_scrollbar = ttk.Scrollbar(
        terminal_container, orient="vertical", command=terminal.yview)
    terminal_scrollbar.grid(row=0, column=1, sticky="ns")

    def sync_scroll(first, last):  # appelé quand le texte se deplace
        scrollbar.set(first, last)  # met a jour position scollbarr
        # alligne les numéro sur le meme first
        line_numbers.yview_moveto(first)

    def scroll_both(*args):  # viens de la scrollbarr
        text.yview(*args)  # fait defiler zone text
        line_numbers.yview(*args)  # defiler zone numero

    def line_number_mousewheel(event):  # molette sur num ligne
        if getattr(event, "num", None) == 4:  # haut Linux
            text.yview_scroll(-1, "units")  # -1 fait monter
        elif getattr(event, "num", None) == 5:  # bas Linux
            text.yview_scroll(1, "units")  # 1 fait baisser
        else:
            text.yview_scroll(int(-1 * (event.delta / 120)),
                              "units")  # Windows / mac
        update_line_numbers(text)
        return "break"

    # quand text se deplace appel a la fonction
    text.configure(yscrollcommand=sync_scroll)
    # quand on bouge scollbarr appel a la fonction
    scrollbar.configure(command=scroll_both)

    terminal.configure(yscrollcommand=terminal_scrollbar.set)

    # bindings pour la suggestion d'autocompletion
    text.bind("<KeyRelease>", on_keyrelease_completion)
    text.bind("<Escape>", hide_completion)
    # Processus du shell du terminal
    terminal_process = [None]
    command_history = []
    # Utiliser une liste pour permettre la modification dans les fonctions imbriquées
    history_index = [-1]
    # Tracker du répertoire de travail actuel
    current_working_directory = [os.getcwd()]

    # Ajouter aux listes en premier pour que get_prompt() puisse accéder aux indices
    text_widgets.append(text)
    line_number_widgets[text] = line_numbers
    terminal_widgets[text] = terminal
    # Tracker du répertoire de travail actuel
    working_directories[text] = os.getcwd()
    filenames.append(None)  # pas de nom au debut

    current_tab_index = len(text_widgets) - 1

    def get_prompt():
        return f"$ {working_directories.get(text, os.getcwd())} "

    terminal.config(state="normal")
    terminal.insert(END, get_prompt(), "prompt")

    def execute_command(event=None):
        prompt_text = get_prompt()
        line_start = terminal.index("end-2c linestart")
        line_content = terminal.get(line_start, "end-1c")

        # Extraire la commande après le prompt
        if prompt_text in line_content:
            command = line_content.replace(prompt_text, "").strip()
        else:
            # Plan B: essayer d'obtenir tout après "$"
            parts = line_content.split("$ ", 1)
            command = parts[-1].strip() if len(parts) > 1 else line_content.strip()

        if command:
            command_history.append(command)
            history_index[0] = -1  # Réinitialiser l'indice de l'historique
            terminal.insert(END, "\n", "output")

            def run_cmd():
                try:
                    # Handle clear command specially
                    if command.strip() == "clear":
                        terminal.delete("1.0", END)
                    # Handle cd command specially
                    elif command.strip().startswith("cd "):
                        path = command.strip()[3:].strip()
                        try:
                            new_path = os.path.expanduser(path)
                            if not os.path.isabs(new_path):
                                new_path = os.path.join(
                                    working_directories.get(text, os.getcwd()), new_path)
                            new_path = os.path.abspath(new_path)
                            if os.path.isdir(new_path):
                                working_directories[text] = new_path
                            else:
                                terminal.insert(
                                    END, f"cd: no such file or directory: {path}\n", "output")
                        except Exception as e:
                            terminal.insert(END, f"cd: error: {e}\n", "output")
                    elif command.strip() == "cd":
                        # cd with no arguments goes to home
                        working_directories[text] = os.path.expanduser("~")
                    else:
                        # Execute regular command in current working directory
                        result = subprocess.run(command, shell=True, capture_output=True,
                                                text=True, timeout=30, cwd=working_directories.get(text, os.getcwd()))
                        output = result.stdout + result.stderr
                        terminal.insert(
                            END, output if output else "", "output")
                except subprocess.TimeoutExpired:
                    terminal.insert(END, "[Command timed out]\n", "output")
                except Exception as e:
                    terminal.insert(END, f"[Error: {e}]\n", "output")
                terminal.insert(END, get_prompt(), "prompt")
                terminal.see(END)
            threading.Thread(target=run_cmd, daemon=True).start()
        else:
            terminal.insert(END, "\n", "output")
            terminal.insert(END, get_prompt(), "prompt")
        terminal.see(END)
        return "break"

    def handle_up_arrow(event=None):
        """Show previous command from history."""
        if not command_history:
            return "break"

        prompt_text = get_prompt()
        line_start = terminal.index("end-2c linestart")
        line_end = terminal.index("end-1c")

        # Passer à l'élément d'historique suivant
        if history_index[0] < len(command_history) - 1:
            history_index[0] += 1
            command = command_history[-(history_index[0] + 1)]

            # Remplacer le contenu de la ligne actuelle par la commande d'historique
            terminal.delete(line_start, line_end)
            terminal.insert(line_start, prompt_text, "prompt")
            terminal.insert(END, command, "output")
            terminal.see(END)
        return "break"

    def handle_down_arrow(event=None):
        """Show next command from history."""
        if not command_history:
            return "break"

        prompt_text = get_prompt()
        line_start = terminal.index("end-2c linestart")
        line_end = terminal.index("end-1c")

        # Passer à l'élément d'historique précédent ou effacer la ligne
        if history_index[0] > 0:
            history_index[0] -= 1
            command = command_history[-(history_index[0] + 1)]
            terminal.delete(line_start, line_end)
            terminal.insert(line_start, prompt_text, "prompt")
            terminal.insert(END, command, "output")
        elif history_index[0] == 0:
            history_index[0] = -1
            terminal.delete(line_start, line_end)
            terminal.insert(line_start, prompt_text, "prompt")

        terminal.see(END)
        return "break"

    terminal.bind("<Return>", execute_command)
    terminal.bind("<Up>", handle_up_arrow)
    terminal.bind("<Down>", handle_down_arrow)

    def protect_terminal(event=None):
        """Empêcher la modification des commandes précédentes et du prompt. Seule la modification après le prompt est autorisée."""
        line_start = terminal.index("end-2c linestart")
        cursor_index = terminal.index("insert")

        # Si le curseur est avant la ligne actuelle, empêcher l'action
        if terminal.compare(cursor_index, "<", line_start):
            return "break"

        # Obtenir le texte du prompt pour déterminer où il finit
        prompt_text = get_prompt()
        prompt_end_index = terminal.index(f"{line_start}+{len(prompt_text)}c")

        # Empêcher la suppression si elle affecterait le prompt
        if event.keysym == "BackSpace":
            # BackSpace supprime le caractère avant le curseur
            # Empêcher si le curseur est au ou avant la fin du prompt
            if terminal.compare(cursor_index, "<=", prompt_end_index):
                return "break"
        elif event.keysym == "Delete":
            # Supprimer enlève le caractère au curseur
            # Empêcher si le curseur est avant ou au prompt end
            if terminal.compare(cursor_index, "<", prompt_end_index):
                return "break"

        return None  # Autoriser l'action

    def prevent_key_edit(event=None):
        """Empêcher la saisie dans les anciennes lignes - rediriger le curseur à la fin."""
        line_start = terminal.index("end-2c linestart")
        cursor_index = terminal.index("insert")

        # Si on essaie d'éditer avant la ligne actuelle, déplacer le curseur à la fin
        if terminal.compare(cursor_index, "<", line_start):
            terminal.mark_set("insert", END)
            return "break"

        return None

    # Bind protection to common editing keys
    terminal.bind("<BackSpace>", protect_terminal)
    terminal.bind("<Delete>", protect_terminal)
    # Ctrl+H is backspace on some systems
    terminal.bind("<Control-h>", protect_terminal)

    # Empêcher la saisie dans les anciennes lignes en redirigeant vers la fin
    terminal.bind("<KeyPress>", prevent_key_edit, add="+")

    # "bind -> quand cet evenement arrive sur ce widget, execute cette fonction.
    line_numbers.bind("<MouseWheel>", line_number_mousewheel)  # win / mac
    line_numbers.bind("<Button-4>", line_number_mousewheel)  # linux
    line_numbers.bind("<Button-5>", line_number_mousewheel)  # linux

    # a chaque event clic scroll....
    for sequence in ("<KeyRelease>", "<ButtonRelease-1>", "<MouseWheel>", "<Button-4>", "<Button-5>", "<Configure>"):
        def on_text_event(event, tw=text):
            # quand un envent arrive mettre a jour les lignes
            update_line_numbers(tw)
            schedule_indent_guides(tw)
        text.bind(sequence, on_text_event, add="+")  # update imediat

    for sequence in ("<<Paste>>", "<<Cut>>", "<<Undo>>", "<<Redo>>", "<Return>", "<BackSpace>", "<Delete>"):
        def on_text_change_event(event, tw=text):
            # update apres l'action + ajouter un séparateur d'undo
            root.after_idle(lambda: update_line_numbers(tw))
            root.after_idle(lambda: tw.edit_separator())
            schedule_indent_guides(tw)
        text.bind(sequence, on_text_change_event, add="+")

    # Ajouter un séparateur après chaque frappe de caractère pour bien délimiter les actions
    def on_char_input(event):
        # Ajouter un séparateur après l'insertion du caractère
        root.after_idle(lambda: text.edit_separator())

    text.bind("<KeyPress>", on_char_input, add="+")

    text.bind("<Return>", auto_indent_on_return)

    notebook.add(onglet)
    # va lui mettre le nom en fonction de cette fonction
    update_tab_title(len(text_widgets)-1)
    notebook.select(onglet)

    # Active la coloration dès la création de l'onglet.
    # Donc pas besoin de boucle: chaque frappe sera interceptée automatiquement.
    enable_syntax_highlighting(text)

    # Active le glisser-déposer de sélection dans cet onglet.
    enable_drag_drop(text)
    # Active la fermeture automatique des paires dans cet onglet.
    enable_auto_close_pairs(text)
    update_line_numbers(text)  # premiere initialisation
    update_indent_guides(text)  # premiere initialisation guides


def newFile():
    current_index, current_text = get_current_tab()
    if current_text is None:
        return
    filenames[current_index] = None
    current_text.delete("1.0", END)
    update_tab_title(current_index)
    update_line_numbers(current_text)  # re initisalisation



def close_current_tab(tab_index=None):
    if tab_index is None:
        # recup position et le widget de texte
        current_index, current_text = get_current_tab()
    else:
        current_index = tab_index
        if current_index < 0 or current_index >= len(text_widgets):
            return False
        current_text = text_widgets[current_index]

    if current_text is None:
        return False

    # Vérifie si le texte a été modifié depuis la dernière sauvegarde
    if current_text.edit_modified():
        # pour voir quel onglet c'est on va dessus
        notebook.select(current_index)
        tab_title = notebook.tab(current_index, "text")
        answer = messagebox.askyesnocancel(
            "Sauvegarder ?", f"Voulez-vous sauvegarder les modifications de l'onglet {tab_title} avant de quitter ?")
        if answer:  # Oui
            if not saveFile():
                return False
        elif answer is None:
            return False
        # Non : on sauvegarde pas

    # on enleve le texte du dico si existe pas none
    percolator = syntax_percolators.pop(current_text, None)
    if percolator is not None:
        percolator.close()

    line_number_widgets.pop(current_text, None)  # supp enresitreme num ligne
    terminal_widgets.pop(current_text, None)
    working_directories.pop(current_text, None)

    notebook.forget(current_index)  # retire de l'UI
    text_widgets.pop(current_index)  # supp de notre liste
    filenames.pop(current_index)  # supp le nom

    if not text_widgets:
        newTab()  # si plus d'onglet on en ouvre un nouveau
        return True

    # on parcours de l'onglet fermé à la fin
    for index in range(current_index, len(text_widgets)):
        update_tab_title(index)

    return True


def close_tab_middle_click(event):
    """Ferme l'onglet cliqué avec la molette."""
    try:
        # @ = coordonnées f-string Python : insérer des variables dans une chaîne.
        tab_index = notebook.index(f"@{event.x},{event.y}")
    except TclError:
        return
    close_current_tab(tab_index)
    return "break"


def saveFile():
    current_index, current_text = get_current_tab()
    if current_text is None:
        return False
    if filenames[current_index] is None:
        return saveAs()
    else:
        try:
            t = current_text.get("1.0", END)
            with open(filenames[current_index], 'w', encoding='utf-8') as f:
                f.write(t)
            current_text.edit_modified(False)
            update_tab_title(current_index)
            return True
        except Exception as e:
            messagebox.showerror("Error", f"Could not save file: {e}")
            return False


def saveAs():
    current_index, current_text = get_current_tab()
    if current_text is None:
        return False
    path = filedialog.asksaveasfilename(defaultextension='.py')
    if not path:
        return False
    try:
        t = current_text.get("1.0", END)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(t)
        filenames[current_index] = path  # mémorise le nom pour cet onglet
        working_directories[current_text] = os.path.dirname(path)
        current_text.edit_modified(False)
        update_tab_title(current_index)
        return True
    except Exception as e:
        messagebox.showerror(title="Oops", message=f"Unable to save file: {e}")
        return False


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
        # mémorise le nom du fichier pour cet onglet
        filenames[current_index] = path
        working_directories[current_text] = os.path.dirname(path)
        update_tab_title(current_index)
        update_line_numbers(current_text)
    except Exception as e:
        messagebox.showerror("Error", f"Could not open file: {e}")


def showAbout():
    about_window = Toplevel(root)
    about_window.title("About")
    about_window.resizable(False, False)
    about_window.transient(root)
    about_window.grab_set()

    Label(about_window, text="Purcode a Python Text Editor").pack(
        padx=16, pady=(14, 8))
    Label(about_window, text="Site web :").pack(padx=16, pady=(0, 4))

    url_entry = Entry(about_window, width=42, justify="center")
    url_entry.insert(0, "https://purcode.borrelly-betta.ts.net/")
    url_entry.configure(state="readonly")
    url_entry.pack(padx=16, pady=(0, 8))

    def open_site(event=None):
        webbrowser.open("https://purcode.borrelly-betta.ts.net/")

    link_label = Label(about_window, text="Ouvrir le site web",
                       fg="blue", cursor="hand2")
    link_label.pack(padx=16, pady=(0, 12))
    link_label.bind("<Button-1>", open_site)

    Label(about_window, text="Version").pack(padx=16, pady=(4, 2))
    Label(about_window, text=f"Version courante : {version}").pack(
        padx=16, pady=(0, 4))

    def open_versions_page(event=None):
        webbrowser.open(
            "https://purcode.borrelly-betta.ts.net/index.php/les-anciennes-versions/")

    update_label = Label(
        about_window, text="Vérifiez que vous êtes à jour", fg="blue", cursor="hand2")
    update_label.pack(padx=16, pady=(0, 12))
    update_label.bind("<Button-1>", open_versions_page)

    Button(about_window, text="Fermer",
           command=about_window.destroy).pack(pady=(0, 14))


def reportBeug():
    about_window = Toplevel(root)
    about_window.title("rapport de beug")
    about_window.resizable(False, False)
    about_window.transient(root)
    about_window.grab_set()

    Label(about_window, text="un probleme avec Purcode ?").pack(
        padx=16, pady=(14, 8))

    def open_site(event=None):
        webbrowser.open("https://purcode.borrelly-betta.ts.net/#rapportBeug")

    link_label = Label(
        about_window, text="Envoyer un rapport de beug", fg="blue", cursor="hand2")
    link_label.pack(padx=16, pady=(0, 12))
    link_label.bind("<Button-1>", open_site)

    Button(about_window, text="Fermer",
           command=about_window.destroy).pack(pady=(0, 14))


def open_search_window():
    new_search_window = Toplevel(root)
    new_search_window.title("Search")
    new_search_window.geometry("300x160")
    new_search_window.resizable(True, True)

    Label(new_search_window, text="Texte à rechercher: ").pack(pady=10)

    texte_entree = Entry(new_search_window, width=35)
    texte_entree.pack(pady=5)

    def close_search():
        current_index, current_text = get_current_tab()
        if current_text:
            current_text.tag_remove("highlight", "1.0", END)
        new_search_window.destroy()

    new_search_window.protocol("WM_DELETE_WINDOW", close_search)

    button_rechercher = ttk.Button(
        new_search_window, text="Rechercher", command=lambda: search_text(texte_entree.get())).pack(pady=5)
    button_fermer = ttk.Button(new_search_window, text="Fermer",
                               command=close_search).pack(pady=5)


def open_replace_window():
    new_replace_window = Toplevel(root)
    new_replace_window.title("Replace")
    new_replace_window.geometry("300x200")
    new_replace_window.resizable(True, True)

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


def search_text(pattern):
    current_index, current_text = get_current_tab()

    current_text.tag_remove("highlight", "1.0", END)

    start = "1.0"
    while True:
        pos = current_text.search(pattern, start, stopindex=END)
        if not pos:
            break

        end = f"{pos}+{len(pattern)}c"
        current_text.tag_add("highlight", pos, end)
        start = end

    current_text.tag_config("highlight", background="cyan")


def replace_text(pattern, replacement):
    current_index, current_text = get_current_tab()

    if not current_text or not pattern:
        return

    start = "1.0"

    while True:
        pos = current_text.search(pattern, start, stopindex=END)
        if not pos:
            break

        end = f"{pos}+{len(pattern)}c"
        current_text.delete(pos, end)

        current_text.insert(pos, replacement)

        start = f"{pos}+{len(replacement)}c"

    update_line_numbers(current_text)  # modification probable donc recalcul


def go_to_line_action(event=None):
    """Déplace le curseur vers le numéro de ligne demandé."""
    _, current_text = get_current_tab()
    if current_text is None:
        return "break"

    total_lines = int(current_text.index("end-1c").split(".")[0])
    line_number = simpledialog.askinteger(
        "Go to Line",
        f"Aller à la ligne (1-{total_lines}) :",
        parent=root,
        minvalue=1,
        maxvalue=total_lines,
    )

    if line_number is None:
        return "break"

    # format ligne.colonne.
    target_index = f"{line_number}.0"
    # placer le curseur à la ligne voulu
    current_text.mark_set("insert", target_index)
    # supprimer le surlignement si on en a
    current_text.tag_remove("sel", "1.0", END)
    # faire defiler l'editeur à la ligne voulu pour qu'on le voit
    current_text.see(target_index)
    current_text.focus_set()
    return "break"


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


def _get_selected_region_bounds(text_widget):
    """Retourne les bornes de region a traiter (selection ou ligne courante)."""
    try:
        start = text_widget.index("sel.first linestart")
        end = text_widget.index("sel.last")  # position fin de selec
        if not end:
            raise TclError("empty selection end index")

        has_selection = True
        end = text_widget.index(f"{end} lineend")  # aller en fin de ligne
    except TclError:
        start = text_widget.index("insert linestart")
        # si pas de selection prend la fin de ligne
        end = text_widget.index("insert lineend")
        has_selection = False

    return start, end, has_selection


def _replace_region_and_restore_selection(text_widget, start, end, new_text, keep_selection):
    """Remplace une region et restaure la selection si necessaire."""
    text_widget.edit_separator()  # ce remplacement sera une seule action Ctrl+Z
    text_widget.delete(start, end)  # delete tt entre start et end
    text_widget.insert(start, new_text)  # insert le new text
    new_end = text_widget.index(f"{start}+{len(new_text)}c")

    text_widget.tag_remove("sel", "1.0", END)  # enlever la selection
    if keep_selection:
        text_widget.tag_add("sel", start, new_end)  # la garder


def indent_region(event=None):
    _, current_text = get_current_tab()
    if current_text is None:
        return "break"

    start, end, has_selection = _get_selected_region_bounds(current_text)
    region_text = current_text.get(start, end)
    indent_unit = "\t"

    indented_text = "\n".join(
        indent_unit + line for line in region_text.split("\n"))
    _replace_region_and_restore_selection(
        current_text, start, end, indented_text, has_selection)

    current_text.focus_set()
    current_text.see(start)
    return "break"


def dedent_region(event=None):
    _, current_text = get_current_tab()
    if current_text is None:
        return "break"

    start, end, has_selection = _get_selected_region_bounds(current_text)
    region_text = current_text.get(start, end)

    def remove_one_indent(line):
        if line.startswith("\t"):
            return line[1:]
        if line.startswith(" " * INDENT_WIDTH):
            return line[INDENT_WIDTH:]
        return line

    dedented_text = "\n".join(remove_one_indent(line)
                              for line in region_text.split("\n"))
    _replace_region_and_restore_selection(
        current_text, start, end, dedented_text, has_selection)

    current_text.focus_set()
    current_text.see(start)
    update_line_numbers(current_text)
    return "break"


def enable_drag_drop(text_widget):
    """Activer le glisser-déposer pour le texte sélectionné"""
    # on mémorise l'état de départ et la sélection
    drag_data = {"dragging": False, "sel_start": None, "sel_end": None}

    def on_mouse_down(event):
        # si on clique à l'intérieur d'une sélection existante, on commence un glisser
        try:
            sel_start = text_widget.index("sel.first")
            sel_end = text_widget.index("sel.last")
            cursor_index = text_widget.index(f"@{event.x},{event.y}")
            if text_widget.compare(cursor_index, ">=", sel_start) and text_widget.compare(cursor_index, "<=", sel_end):
                drag_data["dragging"] = True
                drag_data["sel_start"] = sel_start
                drag_data["sel_end"] = sel_end
        except TclError:
            drag_data["dragging"] = False

    def on_mouse_move(event):
        if drag_data["dragging"]:
            # empêcher la sélection par défaut pendant le déplacement
            return "break"

    def on_mouse_release(event):
        if not drag_data["dragging"]:
            return

        sel_start = drag_data["sel_start"]
        sel_end = drag_data["sel_end"]

        # position où l'utilisateur relâche le bouton
        try:
            drop_index = text_widget.index(f"@{event.x},{event.y}")
        except TclError:
            drop_index = text_widget.index(END)

        # on ne fait rien si on relâche à l'intérieur de la sélection d'origine
        if text_widget.compare(drop_index, ">=", sel_start) and text_widget.compare(drop_index, "<=", sel_end):
            drag_data["dragging"] = False
            return "break"

        # on utilise une marque pour que l'index suive les modifications
        text_widget.mark_set("._drop_mark", drop_index)
        text_widget.mark_gravity("._drop_mark", LEFT)

        # récupérer le texte avant suppression
        selected_text = text_widget.get(sel_start, sel_end)
        # supprimer la sélection
        text_widget.delete(sel_start, sel_end)

        # récupérer l'index ajusté par la marque
        drop_index = text_widget.index("._drop_mark")
        text_widget.mark_unset("._drop_mark")

        # insérer et selectionner le texte déplacé
        text_widget.insert(drop_index, selected_text)
        text_widget.tag_add("sel", drop_index,
                            f"{drop_index}+{len(selected_text)}c")

        drag_data["dragging"] = False
        return "break"

    text_widget.bind("<Button-1>", on_mouse_down)
    text_widget.bind("<B1-Motion>", on_mouse_move)
    text_widget.bind("<ButtonRelease-1>", on_mouse_release)


def run_code():
    """Exécute le code Python de l'onglet courant dans le terminal intégré."""
    current_index, current_text = get_current_tab()
    if current_text is None:
        return

    terminal = terminal_widgets.get(current_text)
    if terminal is None:
        return

    filename = filenames[current_index]

    # Si le fichier n'a pas été sauvegardé, on le sauvegarde d'abord
    if filename is None:
        if not saveAs():
            return
        filename = filenames[current_index]

    # Créer la commande pour exécuter le fichier Python
    python_executable = get_python_executable()
    command_display = f'"{python_executable}" "{filename}"'
    working_directory = working_directories.get(current_text, os.getcwd())

    # Ajouter la commande au terminal et l'exécuter
    terminal.config(state="normal")

    # Obtenir le prompt courant
    prompt_text = f"$ {working_directory} "

    # Insérer le prompt et la commande
    terminal.insert(END, prompt_text, "prompt")
    terminal.insert(END, command_display, "output")
    terminal.insert(END, "\n")

    # Récupérer les informations nécessaires
    line_start = terminal.index("end-2c linestart")

    # Exécuter la commande
    terminal.config(state="normal")

    # Simuler l'exécution en appelant execute_command
    import subprocess
    import threading

    def run_cmd():
        try:
            result = subprocess.run(
                [python_executable, filename],
                cwd=working_directory,
                capture_output=True,
                text=True
            )

            terminal.config(state="normal")
            if result.stdout:
                terminal.insert(END, result.stdout, "output")
            if result.stderr:
                terminal.insert(END, result.stderr, "output")

            # Ajouter un nouveau prompt à la fin
            terminal.insert(END, f"\n{prompt_text}", "prompt")
            terminal.config(state="normal")
            terminal.see(END)
        except Exception as e:
            terminal.config(state="normal")
            terminal.insert(END, f"Erreur: {str(e)}\n", "output")
            terminal.insert(END, f"\n{prompt_text}", "prompt")
            terminal.see(END)

    thread = threading.Thread(target=run_cmd, daemon=True)
    thread.start()
    terminal.see(END)


def theme_switch(theme):
    disable_syntax_highlighting()
    root.tk.call('set_theme', theme)
    if theme == "dark":
        current_background = "#333333"

    if theme == "light":
        current_background = "#f0f0f0"

    for text in text_widgets:
        enable_syntax_highlighting(text)
        line_number_widgets[text].config(bg=current_background)


def open_theme_window():
    new_theme_window = Toplevel(root)
    new_theme_window.title("theme")
    new_theme_window.geometry("300x150")
    new_theme_window.resizable(False, False)

    button_light_theme = ttk.Button(
        new_theme_window, text="Thème blanc", command=lambda: theme_switch('light')).pack(pady=5)
    button_dark_theme = ttk.Button(
        new_theme_window, text="Thème sombre", command=lambda: theme_switch('dark')).pack(pady=5)


def background_color_switch(color):

    disable_syntax_highlighting()
    root.tk.call('set_background', color)

    for text in text_widgets:
        enable_syntax_highlighting(text)
        line_number_widgets[text].config(bg=color)


def open_colors_window():
    new_theme_window = Toplevel(root)
    new_theme_window.title("background color")
    new_theme_window.geometry("300x150")
    new_theme_window.resizable(False, False)

    button_red = ttk.Button(new_theme_window, text="Rouge",
                            command=lambda: background_color_switch(colors["red"])).pack(pady=5)
    button_blue = ttk.Button(new_theme_window, text="Bleu",
                             command=lambda: background_color_switch(colors["blue"])).pack(pady=5)


def text_color_switch(color):
    disable_syntax_highlighting()
    root.tk.call('set_text', color)

    for text in text_widgets:
        enable_syntax_highlighting(text)


def open_text_colors_window():
    new_theme_window = Toplevel(root)
    new_theme_window.title("text color")
    new_theme_window.geometry("300x150")
    new_theme_window.resizable(False, False)

    button_red = ttk.Button(new_theme_window, text="Rouge",
                            command=lambda: text_color_switch(colors["red"])).pack(pady=5)
    button_blue = ttk.Button(new_theme_window, text="Bleu",
                             command=lambda: text_color_switch(colors["blue"])).pack(pady=5)


def renommer_identifiants(pattern, to_case_func):
    current_index, current_text = get_current_tab()

    start = "1.0"
    renames = {}

    while True:
        pos = current_text.search(r"^", start, stopindex=END, regexp=True)
        if not pos:
            break

        line_end = current_text.index(f"{pos} lineend")
        line_text = current_text.get(pos, line_end)

        match = re.search(pattern, line_text)
        if match:
            old_name = match.group(1)
            new_name = to_case_func(old_name)

            if old_name != new_name:
                renames[old_name] = new_name

        start = f"{line_end}+1c"

        print(f"renames trouvés: {renames}")

    for ancien, nouveau in renames.items():
        start = "1.0"
        while True:
            pos = current_text.search(
                rf"\m{re.escape(ancien)}\M", start, stopindex=END, regexp=True)
            if not pos:
                break

            end = f"{pos}+{len(ancien)}c"
            current_text.delete(pos, end)
            current_text.insert(pos, nouveau)

            start = f"{pos}+{len(nouveau)}c"

    update_line_numbers(current_text)  # modification probable donc recalcul


def to_snake_case(name):
    # camelCase / PascalCase → snake_case
    s = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1_\2', name)
    s = re.sub(r'([a-z\d])([A-Z])', r'\1_\2', s)
    return s.lower()


def to_pascal_case(name):
    return ''.join(word.capitalize() for word in name.split('_'))


def to_upper_snake_case(name):
    return to_snake_case(name).upper()


def renommer_fonctions():
    renommer_identifiants(
        r"def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", to_snake_case)


def renommer_classes():
    renommer_identifiants(r"class\s+([A-Za-z_][A-Za-z0-9_]*)", to_pascal_case)


def renommer_variables():
    renommer_identifiants(
        r"(?<![.\w])([a-z][a-zA-Z0-9]*[A-Z][a-zA-Z0-9_]*)\s*=(?!=)", to_snake_case)


def renommer_pep8():
    renommer_fonctions()
    renommer_classes()
    renommer_variables()


def update_suggestions():
    index, text = get_current_tab()
    code = text.get("1.0", tk.END)

    variables = re.findall(r'\b(\w+)\s*=', code)
    functions = re.findall(r'def\s+(\w+)\s*\(', code)
    classes = re.findall(r'class\s+(\w+)', code)

    return list(set(variables + functions + classes))


def show_completion(x, y, suggestions):
    """Display the listbox at (x, y) with given suggestions."""
    global suggestions_list
    suggestions_list.delete(0, tk.END)
    for s in suggestions:
        suggestions_list.insert(tk.END, s)

    suggestions_list.place(x=x + 50, y=y + 60)
    suggestions_list.lift()


def hide_completion(event=None):
    global suggestions_list
    suggestions_list.place_forget()


def on_keyrelease_completion(event):
    code_suggestions = update_suggestions()
    all_suggestions = keyword.kwlist + code_suggestions

    if event.keysym == "Escape":
        return
    current_index, current_text = get_current_tab()

    cursor_index = current_text.index(tk.INSERT)
    line, col = map(int, cursor_index.split("."))
    line_text = current_text.get(f"{line}.0", f"{line}.{col}")
    current_word = line_text.split()[-1] if line_text.split() else ""

    matches = [kw for kw in all_suggestions if kw.startswith(
        current_word) and kw != current_word]

    if matches:
        bbox = current_text.bbox(tk.INSERT)
        if bbox:
            x, y, _, h = bbox
            show_completion(x, y + h, matches)
    else:
        hide_completion()


def open_macros_window():
    new_macro_window = Toplevel(root)
    new_macro_window.title("Macros")
    new_macro_window.geometry("600x400")
    new_macro_window.resizable(False, False)

    Label(new_macro_window, text="raccourcis à rajouter: ").pack(pady=10)
    entree_utilisateur_raccourcis = Entry(new_macro_window, width=35)
    entree_utilisateur_raccourcis.pack(pady=5)

    Label(new_macro_window, text="nom du raccourcis: ").pack(pady=10)
    entree_utilisateur_nom_racouricis = Entry(new_macro_window, width=35)
    entree_utilisateur_nom_racouricis.pack(pady=5)

    button_remplacer = ttk.Button(
        new_macro_window, text="Ajouter", command=lambda: set_macros(entree_utilisateur_nom_racouricis.get(), entree_utilisateur_raccourcis.get())).pack(pady=5)


def macros(text):
    _, current_text = get_current_tab()
    if current_text is None:
        return

    current_text.focus_set()

    try:
        sel_start = current_text.index("sel.first")
        sel_end = current_text.index("sel.last")
    except TclError:
        sel_start = current_text.index("insert")
        sel_end = sel_start

    if sel_start != sel_end:
        current_text.delete(sel_start, sel_end)

    current_text.insert(sel_start, text)
    current_text.mark_set("insert", f"{sel_start}+{len(text)}c")
    current_text.edit_separator()
    update_line_numbers(current_text)
    schedule_indent_guides(current_text)


def set_macros(name, str):
    bouton = ttk.Button(button_frame, text=name, command=lambda: (macros(str))
                        )
    bouton.pack(side=tk.LEFT)

    raccourcis[name] = str
    json_raccourcis = json.dumps(raccourcis, indent=1)
    with open("Raccourcis.json", "w") as f:
        f.write(json_raccourcis)


if raccourcis_json != {}:
    for raccourcis_nom, raccourcis_commande in raccourcis_json.items():
        set_macros(raccourcis_nom, raccourcis_commande)

# Menu simple


# ----- Scratch Pad -----
scratchpad_var = BooleanVar(value=False)
_scratchpad_window = None


def toggle_scratch_pad():
    global _scratchpad_window
    if scratchpad_var.get():
        if _scratchpad_window is not None and _scratchpad_window.winfo_exists():
            _scratchpad_window.lift()
            return
        _scratchpad_window = Toplevel(root)
        _scratchpad_window.title("Scratch Pad")
        _scratchpad_window.geometry("400x300")
        scratch_text = Text(_scratchpad_window, undo=True)
        scratch_text.pack(expand=True, fill='both')

        def on_close():
            scratchpad_var.set(False)
            _scratchpad_window.destroy()
        _scratchpad_window.protocol("WM_DELETE_WINDOW", on_close)
    else:
        if _scratchpad_window is not None and _scratchpad_window.winfo_exists():
            _scratchpad_window.destroy()


def not_implemented(feature_name):
    messagebox.showinfo("Info", f"{feature_name} : bientôt disponible")


menubar = Menu(root)

# ----- File -----
filemenu = Menu(menubar, tearoff=0)
filemenu.add_command(label="New Tab", command=newTab, accelerator="Ctrl+T")
filemenu.add_command(label="New File", command=newFile, accelerator="Ctrl+N")
filemenu.add_command(label="Open...", command=openFile, accelerator="Ctrl+O")
# filemenu.add_command(label="Open Module...", command=lambda: not_implemented("Open Module"))
filemenu.add_command(label="Module Browser",
                     command=lambda: not_implemented("Module Browser"))
# filemenu.add_command(label="Path Browser", command=lambda: not_implemented("Path Browser"))
filemenu.add_separator()
filemenu.add_command(label="Save", command=saveFile, accelerator="Ctrl+S")
filemenu.add_command(label="Save As...", command=saveAs,
                     accelerator="Ctrl+Shift+S")
filemenu.add_separator()
filemenu.add_command(label="Close Window",
                     command=close_current_tab, accelerator="Ctrl+W")
filemenu.add_command(label="Exit", command=root.quit, accelerator="Ctrl+Q")
menubar.add_cascade(label="File", menu=filemenu)

# ----- Edit -----
editmenu = Menu(menubar, tearoff=0)
editmenu.add_command(label="Search", command=open_search_window)
editmenu.add_command(label="Replace", command=open_replace_window)
editmenu.add_command(label="Macros", command=open_macros_window)
# editmenu.add_command(label="Undo", command=text.edit_undo)


editmenu.add_command(label="Undo", command=undo_action, accelerator="Ctrl+Z")
editmenu.add_command(label="Redo", command=redo_action, accelerator="Ctrl+Y")
editmenu.add_separator()
editmenu.add_command(label="Select All",
                     command=select_all_action, accelerator="Ctrl+A")
editmenu.add_command(label="Cut", command=cut_action, accelerator="Ctrl+X")
editmenu.add_command(label="Copy", command=copy_action, accelerator="Ctrl+C")
editmenu.add_command(label="Paste", command=paste_action, accelerator="Ctrl+V")
editmenu.add_separator()
editmenu.add_command(
    label="Find...", command=open_search_window, accelerator="Ctrl+F")
editmenu.add_command(label="Replace...",
                     command=open_replace_window, accelerator="Ctrl+H")
editmenu.add_command(label="Go to Line",
                     command=go_to_line_action, accelerator="Ctrl+G")
# editmenu.add_command(label="Afficher les complétions", command=lambda: not_implemented("Afficher les complétions"))
# editmenu.add_command(label="Afficher l'info-bulle d'appel", command=lambda: not_implemented("Afficher l'info-bulle d'appel"))
menubar.add_cascade(label="Edit", menu=editmenu)

# ----- Format -----
formatmenu = Menu(menubar, tearoff=0)
formatmenu.add_command(label="Format Paragraph",
                       command=lambda: not_implemented("Format Paragraph"))
formatmenu.add_command(label="Indent Region",
                       command=indent_region, accelerator='Ctrl+]')
formatmenu.add_command(label="Dedent Region",
                       command=dedent_region, accelerator="Ctrl+[")
formatmenu.add_command(label="Comment Out Region",
                       command=lambda: not_implemented("Comment Out Region"))
formatmenu.add_command(label="Uncomment Region",
                       command=lambda: not_implemented("Uncomment Region"))
formatmenu.add_command(label="snake_case functions",
                       command=renommer_fonctions)
formatmenu.add_command(label="PascalCase classes", command=renommer_classes)
formatmenu.add_command(label="snake_case variables",
                       command=renommer_variables)
formatmenu.add_command(label="Rename to PEP8", command=renommer_pep8)
menubar.add_cascade(label="Format", menu=formatmenu)

# ----- Run -----
runmenu = Menu(menubar, tearoff=0)
runmenu.add_command(label="Run code",
                    command=run_code)
# runmenu.add_command(label="Check Module", command=lambda: not_implemented("Check Module"))
# runmenu.add_command(label="Python Shell", command=lambda: not_implemented("Python Shell"))
menubar.add_cascade(label="Run", menu=runmenu)

# ----- Options -----
optionsmenu = Menu(menubar, tearoff=0)
optionsmenu.add_command(label="Configure editeur",
                        command=lambda: not_implemented("Configure editeur"))
optionsmenu.add_command(label="Show Line Numbers",
                        command=lambda: not_implemented("Show Line Numbers"))
optionsmenu.add_checkbutton(
    label="Scratch Pad", variable=scratchpad_var, command=toggle_scratch_pad)
menubar.add_cascade(label="Options", menu=optionsmenu)

# ----- Window -----
windowmenu = Menu(menubar, tearoff=0)
windowmenu.add_command(label="No window actions yet", state="disabled")
menubar.add_cascade(label="Window", menu=windowmenu)

# ----- Help -----
helpmenu = Menu(menubar, tearoff=0)
helpmenu.add_command(label="About", command=showAbout)
helpmenu.add_command(label="rapport beug", command=reportBeug)

helpmenu.add_command(label="Python Docs",
                     command=lambda: not_implemented("Python Docs"))
menubar.add_cascade(label="Help", menu=helpmenu)

# ----- Menu personnalisation -----
persomenu = Menu(menubar, tearoff=0)
persomenu.add_command(label="theme", command=open_theme_window)
persomenu.add_command(label="background color", command=open_colors_window)
persomenu.add_command(label="text color", command=open_text_colors_window)

menubar.add_cascade(label="Personnalisation", menu=persomenu)

root.config(menu=menubar)

# ----- Macros -----

# boutton 2 c'est le clique molette
notebook.bind("<Button-2>", close_tab_middle_click)

# Gestion des raccourcis claviers

root.bind("<Control-t>", lambda event: newTab())
root.bind("<Control-n>", lambda event: newFile())
root.bind("<Control-s>", lambda event: saveFile())
root.bind("<Control-S>", lambda event: saveAs())
root.bind("<Control-o>", lambda event: openFile())
root.bind("<Control-f>", lambda event: open_search_window())
root.bind("<Control-h>", lambda event: open_replace_window())
root.bind("<Control-g>", go_to_line_action)
root.bind("<Control-z>", lambda event: undo_action())
root.bind("<Control-y>", lambda event: redo_action())
root.bind("<Control-bracketright>", indent_region)
root.bind("<Control-bracketleft>", dedent_region)
root.bind("<Control-a>", lambda event: select_all_action())
root.bind("<Control-w>", lambda event: close_current_tab())

# Gestion de la fermeture


def on_closing():
    if _app_destroyed:
        return

    # On parcourt du dernier au premier -> eviter probleme d'indice
    indices_onglets_modifies = [
        position for position, widget_text in enumerate(text_widgets)
        if widget_text.edit_modified()
    ]

    for idx in reversed(indices_onglets_modifies):
        notebook.select(idx)
        if not close_current_tab(idx):
            return

    # vérifier s'il en reste
    if not any(w.edit_modified() for w in text_widgets):
        safe_destroy_root()
        return


# quand on ferme avec la croix en haut
root.protocol("WM_DELETE_WINDOW", on_closing)
root.bind("<Control-q>", lambda event: on_closing())

# Crée le premier onglet par défaut
newTab()


root.mainloop()
