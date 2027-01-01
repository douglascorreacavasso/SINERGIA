from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog
import json
from .experiment_schema import synthetic,UNITS
from .interaction_model import analyze,verify_analysis,replication_suite,verify_replications
from .report import save_report,save_effects

BG='#0d192e'; PANEL='#1b2841'; TEXT='#ecf7ff'; NEON='#80f4dd'
class App:
    def __init__(self,root):
        self.root=root;self.study=None;self.result=None;self.result_study=None;self.previous=None;self.pending=True;self.replications=None
        root.title('SINERGIA — Bancada de efeitos combinados')
        root.geometry('1200x680');root.minsize(800,580);root.configure(bg=BG); root.overrideredirect(True)
        bar=tk.Frame(root,bg=PANEL);bar.pack(fill='x')
        try:
            self.icon=tk.PhotoImage(file=str(Path(__file__).resolve().parents[1]/'assets'/'P26-ICON.png'))
            root.iconphoto(True,self.icon)
            tk.Label(bar,image=self.icon,bg=PANEL).pack(side='left',padx=10)
        except tk.TclError: pass
        title=tk.Label(bar,text='SINERGIA  •  Laboratório virtual 2×2',bg=PANEL,fg=NEON,font=('Segoe UI',20,'bold'));title.pack(side='left',padx=10,pady=8)
        def start(e): self.drag=(e.x_root-root.winfo_x(),e.y_root-root.winfo_y())
        def move(e):
            if hasattr(self,'drag'):root.geometry(f'+{e.x_root-self.drag[0]}+{e.y_root-self.drag[1]}')
        title.bind('<ButtonPress-1>',start);title.bind('<B1-Motion>',move)
        tk.Button(bar,text='×',command=root.destroy,bg=PANEL,fg=TEXT,bd=0,font=('Segoe UI',16)).pack(side='right',padx=10)
        tk.Button(bar,text='□',command=self.toggle_size,bg=PANEL,fg=TEXT,bd=0,font=('Segoe UI',14)).pack(side='right')
        tk.Button(bar,text='−',command=self.minimise,bg=PANEL,fg=TEXT,bd=0,font=('Segoe UI',14)).pack(side='right')
        root.bind('<Map>',self.restore)
        style=ttk.Style(root);style.theme_use('clam')
        style.configure('TNotebook',background=BG,borderwidth=0)
        style.configure('TNotebook.Tab',background=PANEL,foreground=TEXT,padding=(16,10),font=('Segoe UI',10))
        style.map('TNotebook.Tab',background=[('selected',NEON)],foreground=[('selected',BG)])
        style.configure('TFrame',background=BG);style.configure('TLabel',background=BG,foreground=TEXT,font=('Segoe UI',10))
        style.configure('TButton',padding=8,background=PANEL,foreground=TEXT)
        style.map('TButton',background=[('active','#38546c')])
        style.configure('Treeview',background=PANEL,fieldbackground=PANEL,foreground=TEXT,rowheight=28)
        style.configure('Treeview.Heading',background='#28405c',foreground=TEXT)
        self.tabs=ttk.Notebook(root);self.tabs.pack(fill='both',expand=True,padx=18,pady=12)
        self.design=ttk.Frame(self.tabs);self.analysis=ttk.Frame(self.tabs);self.proof=ttk.Frame(self.tabs)
        self.tabs.add(self.design,text='01  Definir estudo combinado')
        self.tabs.add(self.analysis,text='02  Comparação de efeitos')
        self.tabs.add(self.proof,text='03  Resultados e provas')
        self.status=tk.StringVar(value='Dados sintéticos • resultados nunca autorizam intervenção real')
        ttk.Label(root,textvariable=self.status).pack(anchor='w',padx=18,pady=(0,10))
        self.build_design();self.build_analysis();self.build_proof();self.generate()
    def toggle_size(self):
        if getattr(self,'maximized',False):self.root.geometry('1200x680');self.maximized=False
        else:self.root.geometry(f'{self.root.winfo_screenwidth()}x{self.root.winfo_screenheight()}+0+0');self.maximized=True
    def minimise(self):self.root.overrideredirect(False);self.root.iconify()
    def restore(self,e):
        if e.widget==self.root and self.root.state()=='normal':self.root.overrideredirect(True)
    def label(self,parent,text):return ttk.Label(parent,text=text,font=('Segoe UI',12,'bold'))
    def build_design(self):
        f=ttk.Frame(self.design,padding=18);f.pack(side='left',fill='y')
        self.fields={}
        for i,(key,label,default) in enumerate([('fa','Fator A','A'),('fb','Fator B','B'),('a','Efeito isolado A','3'),('b','Efeito isolado B','2'),('inter','Interação conhecida','0'),('n','Blocos independentes','32'),('seed','Semente','7'),('noise','Ruído sintético','1')]):
            ttk.Label(f,text=label).grid(row=i,column=0,sticky='w',pady=4);v=tk.StringVar(value=default);self.fields[key]=v;ttk.Entry(f,textvariable=v,width=18).grid(row=i,column=1,padx=12)
        self.unit=tk.StringVar(value='pontos'); ttk.Label(f,text='Unidade comum').grid(row=8,column=0,sticky='w');ttk.Combobox(f,textvariable=self.unit,values=UNITS,state='readonly',width=15).grid(row=8,column=1)
        self.missing=tk.BooleanVar();self.allow=tk.BooleanVar()
        tk.Checkbutton(f,text='Simular combinação ausente',variable=self.missing,bg=BG,fg=TEXT,selectcolor=PANEL).grid(row=9,column=0,columnspan=2,sticky='w')
        tk.Checkbutton(f,text='Excluir blocos incompletos explicitamente',variable=self.allow,bg=BG,fg=TEXT,selectcolor=PANEL).grid(row=10,column=0,columnspan=2,sticky='w')
        self.gen_button=ttk.Button(f,text='Gerar cenário sintético',command=self.generate);self.gen_button.grid(row=11,column=0,columnspan=2,sticky='ew',pady=8)
        self.run_button=ttk.Button(f,text='Comparar efeitos →',command=self.run);self.run_button.grid(row=12,column=0,columnspan=2,sticky='ew')
        ttk.Button(f,text="Voltar analise anterior",command=self.rollback).grid(row=13,column=0,columnspan=2,sticky="ew",pady=4)
        right=ttk.Frame(self.design,padding=18);right.pack(fill='both',expand=True)
        self.label(right,'Matriz 2×2 • quatro condições em cada bloco').pack(anchor='w')
        self.design_tree=ttk.Treeview(right,columns=('cell','label','count'),show='headings',height=4)
        for k,t in zip(('cell','label','count'),('Célula','Condição','Observações')):self.design_tree.heading(k,text=t);self.design_tree.column(k,width=130)
        self.design_tree.pack(fill='x',pady=10)
        ttk.Label(right,text='Controle 00 | A isolado 10 | B isolado 01 | conjunto 11\nEscala aditiva. IDs experimentais únicos. Nenhuma observação real.',wraplength=560).pack(anchor='w')
    def build_analysis(self):
        self.canvas=tk.Canvas(self.analysis,bg=PANEL,height=210,highlightthickness=0);self.canvas.pack(fill='x',padx=18,pady=12)
        self.effect_tree=ttk.Treeview(self.analysis,columns=('name','effect','p','ci','decision'),show='headings',height=4)
        for k,t,w in [('name','Contraste',90),('effect','Efeito',100),('p','p Holm',100),('ci','IC simultâneo 95%',240),('decision','Interpretação',230)]:self.effect_tree.heading(k,text=t);self.effect_tree.column(k,width=w)
        self.effect_tree.pack(fill='x',padx=18)
        self.details=ttk.Label(self.analysis,text='Aguarde cálculo',wraplength=1000);self.details.pack(anchor='w',padx=18,pady=12)
        ttk.Button(self.analysis,text='Resultados e provas →',command=lambda:self.tabs.select(self.proof)).pack(anchor='e',padx=18)
    def build_proof(self):
        self.proof_text=tk.Text(self.proof,bg=PANEL,fg=TEXT,font=('Consolas',10),wrap='word');self.proof_text.pack(fill='both',expand=True,padx=18,pady=12)
        self.proof_text.configure(state='disabled')
        buttons=ttk.Frame(self.proof);buttons.pack(fill='x',padx=18)
        ttk.Button(buttons,text='Exportar relatório JSON',command=self.export).pack(side='left')
        ttk.Button(buttons,text='Exportar efeitos CSV',command=lambda:self.export(True)).pack(side='left',padx=10)
        ttk.Button(buttons,text='Repetir com a mesma semente',command=self.run).pack(side='right')
        row=ttk.Frame(self.proof);row.pack(fill="x",padx=18,pady=4)
        self.rep_count=tk.StringVar(value="8")
        ttk.Label(row,text="Sementes adicionais consecutivas (2–50)").pack(side="left")
        ttk.Entry(row,textvariable=self.rep_count,width=5).pack(side="left",padx=5)
        ttk.Button(row,text="Replicar receita sintética",command=self.replicate).pack(side="left")
        ttk.Button(row,text="Exportar lote verificado",command=self.export_replications).pack(side="left",padx=5)
    def configured_study(self):
        f={k:v.get() for k,v in self.fields.items()}
        return synthetic(float(f["a"]),float(f["b"]),float(f["inter"]),int(f["n"]),int(f["seed"]),float(f["noise"]),self.unit.get(),f["fa"],f["fb"],self.missing.get())
    def draw_design(self):
        self.design_tree.delete(*self.design_tree.get_children())
        for cell,label in [("00","Controle"),("10","A isolado"),("01","B isolado"),("11","Conjunto")]:
            self.design_tree.insert("", "end",values=(cell,label,sum(r["cell"]==cell for r in self.study.rows)))
    def generate(self):
        try:
            study=self.configured_study()
            if self.result is not None and not self.pending and (study.sha()!=self.result["study_sha256"] or self.allow.get()!=self.result["analysis_request"]["allow_incomplete"]):
                self.previous=(self.result_study,self.result)
            self.study=study;self.pending=True;self.draw_design()
            self.status.set(f"Rascunho gerado: {len(study.rows)} observacoes; analise anterior arquivada ate recalcular.")
            return True
        except (ValueError,OverflowError) as e:self.status.set(str(e));return False
    def render_result(self):
        candidate=self.result;self.effect_tree.delete(*self.effect_tree.get_children())
        fmt=lambda x:"-" if x is None else f"{x:.5g}"
        for k,r in candidate["effects"].items():
            ci="-" if r["ci_simultaneous"] is None else " a ".join(fmt(x) for x in r["ci_simultaneous"])
            self.effect_tree.insert("", "end",values=(k,fmt(r["effect"]),fmt(r["p_holm"]),ci,r["interpretation"]))
        self.draw(candidate);b=candidate["baseline"];hold=candidate["holdout"]["comparison"]["rmse"];g=candidate["holdout"]["paired_gain"]
        gain_label={"conditional_interval_improvement":"melhora condicional","conditional_interval_worse":"piora condicional","inconclusive":"inconclusivo","hold_descriptive":"descritivo / HOLD","hold_no_reserved_observations":"sem holdout / HOLD"}.get(g["status"],g["status"])
        self.details.configure(text=f"Esperado aditivo: {b['expected_mean_AB']:.3f} | Observado conjunto: {b['observed_mean_AB']:.3f} {candidate['unit']}\nHoldout fixo: RMSE aditivo={fmt(hold.get('aditivo'))}; interacao treino={fmt(hold.get('interacao_treino'))}. Ganho MSE pareado={fmt(g['mean_squared_error_reduction'])} {g['unit']}; {gain_label}. vitorias/empates/perdas {g['wins']}/{g['ties']}/{g['losses']}. Nao causal.")
        self.proof_text.configure(state="normal");self.proof_text.delete("1.0","end");self.proof_text.insert("1.0",json.dumps(candidate,ensure_ascii=False,indent=2));self.proof_text.configure(state="disabled")
    def run(self):
        if not self.generate():return
        try:
            candidate=analyze(self.study,self.allow.get());self.result=candidate;self.result_study=self.study;self.pending=False
            self.render_result();self.tabs.select(self.analysis);self.status.set(f"{candidate['complete_blocks']}/{candidate['planned_blocks']} blocos completos; {len(candidate['exclusions'])} exclusoes declaradas.")
        except (ValueError,OverflowError) as e:self.status.set(str(e)+" | Resultado anterior arquivado; exportacao bloqueada.")
    def rollback(self):
        if not self.previous:self.status.set("Nenhuma analise anterior nesta sessao");return
        self.study,self.result=self.previous;self.result_study=self.study;self.previous=None;self.pending=False
        g=dict(self.study.generation)
        for field,key in (("a","a"),("b","b"),("inter","interaction"),("n","n"),("seed","seed"),("noise","noise"),("fa","factor_a"),("fb","factor_b")):
            self.fields[field].set(str(g[key]))
        self.unit.set(g["unit"]);self.missing.set(g["missing"]);self.allow.set(self.result["analysis_request"]["allow_incomplete"])
        self.draw_design();self.render_result();self.status.set("Analise anterior restaurada; hashes preservados.")
    def draw(self,r):
        c=self.canvas;c.delete('all');vals=r['cell_means']; low=min(0,*vals.values()); high=max(1,*vals.values()); span=high-low
        c.create_text(15,16,text='Médias por condição • '+r['unit'],anchor='w',fill=NEON,font=('Segoe UI',12,'bold'))
        for i,(k,v) in enumerate(vals.items()):
            x=45+i*165;y=165-(v-low)*105/span;zero=165-(0-low)*105/span
            c.create_rectangle(x,min(y,zero),x+75,max(y,zero),outline='',fill=('#658ca6','#4ce1c2','#7abaff','#d8b8ff')[i])
            c.create_text(x+37,y-12 if v>=0 else y+12,text=f'{v:.3f}',fill=TEXT)
            c.create_text(x+37,188,text=k,fill=TEXT)
    def _current_verified_study(self):
        if self.pending or not self.result or not self.result_study:raise ValueError("Calcule ou restaure um estudo aceito")
        current=self.configured_study()
        if current.sha()!=self.result["study_sha256"] or self.allow.get()!=self.result["analysis_request"]["allow_incomplete"] or not verify_analysis(self.result_study,self.result):
            raise ValueError("Estudo/recibo divergente")
        return current
    def replicate(self):
        try:
            study=self._current_verified_study();n=int(self.rep_count.get())
            if not 2<=n<=50:raise ValueError("2–50 sementes adicionais")
            self.replications=replication_suite(study,[study.seed+i for i in range(1,n+1)],self.allow.get())
            self.proof_text.configure(state="normal");self.proof_text.delete("1.0","end")
            self.proof_text.insert("1.0",json.dumps(self.replications,ensure_ascii=False,indent=2))
            self.proof_text.configure(state="disabled")
            self.status.set("Lote sintético descritivo, não prova externa.")
            return True
        except (ValueError,OverflowError) as e:self.replications=None;self.status.set("HOLD: "+str(e));return False
    def export_replications(self):
        try:
            study=self._current_verified_study()
            if not self.replications or not verify_replications(study,self.replications):raise ValueError("Lote ausente ou divergente")
            p=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("JSON","*.json")])
            if p:
                with Path(p).open("x",encoding="utf8") as f:f.write(json.dumps(self.replications,ensure_ascii=False,indent=2,allow_nan=False))
                self.status.set("Lote sintético exportado localmente.")
        except (ValueError,OverflowError,OSError) as e:self.status.set("HOLD: "+str(e))
    def export(self,csv_mode=False):
        if not self.result or self.pending:self.status.set('Nenhum resultado atual aceito; calcule ou restaure');return
        try:current=self.configured_study()
        except (ValueError,OverflowError):self.status.set('Parametros invalidos; exportacao bloqueada');return
        if current.sha()!=self.result['study_sha256'] or self.allow.get()!=self.result['analysis_request']['allow_incomplete'] or not verify_analysis(self.result_study,self.result):self.status.set('Estudo/recibo divergente; exportacao bloqueada');return
        suffix='.csv' if csv_mode else '.json';p=filedialog.asksaveasfilename(defaultextension=suffix,filetypes=[(suffix,suffix)])
        if p:
            try:(save_effects if csv_mode else save_report)(self.result,p);self.status.set('Relatório aceito exportado; fonte preservada.')
            except (ValueError,OSError) as e:self.status.set(str(e))
def main():
    root=tk.Tk();App(root);root.mainloop()
