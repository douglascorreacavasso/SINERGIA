import tkinter as tk
from sinergia.ui import App
root=tk.Tk();root.withdraw();w=App(root)
try:
    w.run();assert w.result and not w.pending
    pinned=w.result["analysis_sha256"];w.rep_count.set("3")
    assert w.replicate();assert len(w.replications["rows"])==3
    assert w.result["analysis_sha256"]==pinned
    assert "synthetic-replications/1" in w.proof_text.get("1.0","end")
    w.fields["inter"].set("2");assert not w.replicate() and w.replications is None
    assert w.result["analysis_sha256"]==pinned
    print("GUI 6/6: lote real, prova de sementes, resultado original preservado e guarda contra alteração")
finally:root.destroy()
