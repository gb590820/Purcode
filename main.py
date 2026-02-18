from tkinter import *
from tkinter import filedialog, messagebox

# Global variable to store the file name
filename = None

def newFile():
    global filename
    filename = "Untitled"
    text.delete(0.0, END)

def saveFile():
    global filename
    if filename is None:
        saveAs()
    else:
        try:
            t = text.get(0.0, END)
            with open(filename, 'w') as f:
                f.write(t)
        except Exception as e:
            messagebox.showerror("Error", f"Could not save file: {e}")

def saveAs():
    f = filedialog.asksaveasfile(mode='w', defaultextension='.txt')
    if f is None:
        return
    
    filename = f.name 
    t = text.get(0.0, END)
    try:
        f.write(t.rstrip())
    except:
        messagebox.showerror(title="Oops", message="Unable to save file")

def openFile():
    f = filedialog.askopenfile(mode='r')
    if f is None:
        return
    t = f.read()
    text.delete(0.0, END)
    text.insert(0.0, t)

# Main Window Setup
root = Tk()
root.title("Python Text Editor")
root.geometry("400x400") # Sets initial size

# Text Widget
text = Text(root)
root.title("EDT")
text.pack(expand=True, fill='both') # Makes the text box fill the window

# Menu Bar
menubar = Menu(root)
filemenu = Menu(menubar, tearoff=0)
filemenu.add_command(label="New", command=newFile)
filemenu.add_command(label="Open", command=openFile)
filemenu.add_command(label="Save", command=saveFile)
filemenu.add_command(label="Save As", command=saveAs)
filemenu.add_separator()
filemenu.add_command(label="Quit", command=root.quit)

menubar.add_cascade(label="File", menu=filemenu)

root.config(menu=menubar)
root.mainloop()