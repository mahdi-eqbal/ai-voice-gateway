"""Local credential entry. Never pass the value through CMD."""
def ask_key(label, *, _test=None):
    import tkinter as tk
    from tkinter import ttk
    root = tk.Tk()
    root.withdraw()
    root.title('Business Voice Gateway | '+label)
    pane = ttk.Frame(root, padding=18)
    pane.pack()
    ttk.Label(pane, text=label).pack(anchor='w')
    value_var = tk.StringVar()
    field = ttk.Entry(pane, textvariable=value_var, show='*', width=68, font=('Consolas', 11), exportselection=False)
    field.pack(pady=10)
    count = ttk.Label(pane, text='0 characters')
    count.pack(anchor='w', pady=(0,8))
    value_var.trace_add('write', lambda *_: count.configure(text=f'{len(value_var.get())} characters'))
    result = []
    timer = None
    def hide(event=None):
        nonlocal timer
        if timer is not None:
            root.after_cancel(timer)
            timer = None
        field.configure(show='*')
        button.configure(text='Show key')
    def toggle():
        nonlocal timer
        if field.cget('show') == '':
            hide()
            return
        field.configure(show='')
        button.configure(text='Hide key')
        timer = root.after(10000, hide)
    def accept(event=None):
        hide()
        value = field.get().strip()
        if not value or any(c.isspace() for c in value) or not value.isascii():
            root.bell()
            return
        result.append(value)
        field.delete(0, 'end')
        root.destroy()
    button = ttk.Button(pane, text='Show key', command=toggle)
    button.pack(side='left')
    def paste(event=None):
        hide()
        try:
            value = root.clipboard_get().strip()
        except tk.TclError:
            value = ''
        value_var.set('')
        if value and value.isascii() and value.isprintable() and ' ' not in value:
            value_var.set(value)
        else:
            count.configure(text='Copy the key again, then click Paste key')
        field.focus_set()
        return 'break'
    ttk.Button(pane, text='Paste key', command=paste).pack(side='left', padx=8)
    field.bind('<<Paste>>', paste)
    root.bind('<FocusOut>', lambda e: hide() if e.widget is root else None)
    root.bind('<Escape>', lambda e: root.destroy())
    root.bind('<Return>', accept)
    ttk.Button(pane, text='Continue', command=accept).pack(side='right')
    ttk.Button(pane, text='Cancel', command=root.destroy).pack(side='right', padx=8)
    if _test:
        _test(field, button, accept)
    else:
        root.deiconify()
        field.focus_set()
        root.mainloop()
    if not result:
        raise SystemExit('Cancelled.')
    return result.pop()
