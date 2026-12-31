"""Efeito de A/B médio sobre os níveis do outro; interação na escala aditiva."""
def contrast(row):
    c,a,b,ab=(row[k] for k in ('00','10','01','11'))
    expected=a+b-c
    return {'A':((a-c)+(ab-b))/2,'B':((b-c)+(ab-a))/2,'AB':ab-expected,'baseline':c,'A_isolado':a-c,'B_isolado':b-c,'esperado_AB':expected,'observado_AB':ab}
