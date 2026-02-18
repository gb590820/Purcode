from tkinter import *
from tkinter import filedialog, messagebox


class TextEditor:
    def __init__(self, root, title = "Text Editor"):
        self.root = root
        self.root.title(title)
        self.filename = None

        # Zone de texte
        self.text = Text(self.root)
        self.text.pack(expand=True, fill='both')


        # Menu
        self.menubar = Menu(self.root)
        self.filemenu = Menu(self.menubar, tearoff=0)
        self.filemenu.add_command(label="New", command=self.newFile)
        self.filemenu.add_command(label="Open", command=self.openFile)
        self.filemenu.add_command(label="Save", command=self.saveFile)
        self.filemenu.add_command(label="Save As", command=self.saveAs)
        self.filemenu.add_separator()
        self.filemenu.add_command(label="Quit", command=self.root.quit)

        self.menubar.add_cascade(label="File", menu=self.filemenu)
        self.root.config(menu=self.menubar)
   
    def newFile(self):
        self.filename = "Untitled"
        self.text.delete(0.0, END)

    def saveFile(self):
        if self.filename is None:
            self.saveAs()
        else:
            try:
                t = self.text.get(0.0, END)
                with open(self.filename, 'w') as f:
                    f.write(t)
            except Exception as e:
                messagebox.showerror("Error", f"Could not save file: {e}")

    def saveAs(self):
        f = filedialog.asksaveasfile(mode='w', defaultextension='.txt')
        if f is None:
            return
        
        self.filename = f.name 
        t = self.text.get(0.0, END)
        try:
            f.write(t.rstrip())
        except:
            messagebox.showerror(title="Oops", message="Unable to save file")

    def openFile(self):
        f = filedialog.askopenfile(mode='r')
        if f is None:
            return
        t = f.read()
        self.text.delete(0.0, END)
        self.text.insert(0.0, t)




# Main Window Setup
root = Tk()
root.geometry("400x400") 
editor1 = TextEditor(root, "Fenêtre principale")
editor2 = TextEditor(root, "Fenêtre secondaire")

root.mainloop()