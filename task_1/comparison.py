"""Compare all three lazy sorting streams on the same immutable input."""
import time
import tkinter as tk
from tkinter import ttk

from lessons_ui import THEME
from task_1.algorithms import ALGORITHMS, COMPUTATIONS


class Comparison:
    def __init__(self, parent, values):
        self.root = tk.Toplevel(parent)
        self.root.title("Сравнение трёх сортировок")
        self.root.geometry("1020x560")
        self.values = list(values)
        self.frames = {}
        self.iterators = {name: algorithm(self.values) for name, algorithm in ALGORITHMS.items()}
        self.times = {name: 0.0 for name in ALGORITHMS}
        self.counts = {name: 0 for name in ALGORITHMS}
        self.core = {}
        self.timer = None
        ttk.Label(self.root, text="Одинаковые данные. Три разных алгоритма.", style="Title.TLabel").pack(anchor="w", padx=24, pady=20)
        self.canvas = tk.Canvas(self.root, height=230, bg=THEME.palette["surface"], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=24)
        self.canvas.bind("<Configure>", lambda _: self.draw())
        self.table = ttk.Treeview(self.root, columns=("name","comparisons","writes","swaps","steps","core","frames"), show="headings", height=3)
        for key,text in zip(self.table["columns"],("Алгоритм","Сравнения","Записи","Обмены","Шаги","Ядро, мс","Кадры, мс")):
            self.table.heading(key,text=text)
            self.table.column(key,width=130,anchor="center")
        self.table.pack(fill="x",padx=24,pady=16)
        for name,compute in COMPUTATIONS.items():
            started=time.perf_counter()
            compute(self.values)
            self.core[name]=(time.perf_counter()-started)*1000
            self.table.insert("","end",iid=name,values=(name,0,0,0,0,f"{self.core[name]:.3f}",0))
        ttk.Label(self.root,text="Ядро измерено отдельно; кадры и отрисовка не входят в его время. Задержки таймера не учитываются.",style="Muted.TLabel",wraplength=950).pack(anchor="w",padx=24,pady=(0,16))
        self.root.protocol("WM_DELETE_WINDOW",self.close)
        THEME.views.add(self)
        THEME.recolor(self.root)
        self.tick()

    def tick(self):
        self.timer=None
        started=time.perf_counter()
        while self.iterators and time.perf_counter()-started<0.008:
            for name in list(self.iterators):
                tick=time.perf_counter()
                try:
                    frame=next(self.iterators[name])
                except StopIteration:
                    del self.iterators[name]
                    continue
                self.times[name]+=(time.perf_counter()-tick)*1000
                self.frames[name]=frame
                self.counts[name]+=1
                self.table.item(name,values=(name,frame.comparisons,frame.writes,frame.swaps,self.counts[name],
                                             f"{self.core[name]:.3f}",f"{self.times[name]:.3f}"))
        self.draw()
        if self.iterators:
            self.timer=self.root.after(16,self.tick)

    def draw(self):
        self.canvas.delete("all")
        p=THEME.palette
        self.canvas.configure(bg=p["surface"])
        width,height=self.canvas.winfo_width()/3,self.canvas.winfo_height()
        for column,name in enumerate(ALGORITHMS):
            frame=self.frames.get(name)
            values=frame.values if frame else self.values
            self.canvas.create_text(column*width+20,20,text=name,anchor="w",fill=p["text"])
            if not values:
                continue
            low,high=min(0,min(values)),max(0,max(values))
            scale=(height-70)/(high-low or 1)
            baseline=height-25+low*scale
            self.canvas.create_line(column*width+18,baseline,(column+1)*width-18,baseline,fill=p["border"])
            cell=(width-40)/len(values)
            for i,value in enumerate(values):
                x=column*width+20+i*cell
                y=baseline-value*scale
                self.canvas.create_rectangle(x,min(y,baseline),x+max(1,cell-1),max(y,baseline)+1,
                                             fill=p["success"] if frame and frame.kind=="done" else p["accent"],outline="")

    def close(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer=None
        THEME.views.discard(self)
        self.root.destroy()
