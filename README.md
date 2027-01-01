# SINERGIA

**Projeto independente — candidato de desenvolvimento (P26). Não instalado, não homologado como produto final.**

## Escopo funcional e arquitetura

Natureza: Motor/laboratório de efeitos combinados.

Design e fluxo: Definir fatores/teste de interação, visualizar resultados isolados/conjuntos, matrizes, incerteza e replicações. Acesso via programa de pesquisa quando conveniente.

Arquitetura de código e contratos: sinergia/{experiment_schema,baseline,interaction_model,stats,report}; unidades/protocolo e controles registrados. Simulações e estudos benignos.

Motores, reuso e integrações: HEUREKA, MRC, ATLAS, Fábrica de Fórmulas, JANUS.

Etapas/dependências de execução futura: Dados sintéticos aditivos/interativos > ensaios seguros > registrar provas e condições.

Testes e critério de aceite: Detectar efeito independente, combinado e coincidência; teste nulo/negativo, replicação, ausência de prova marcada. Nenhum protocolo perigoso.

Vistas propostas: P26-T01 Definir estudo combinado  |  P26-T02 Comparação de efeitos  |  P26-T03 Resultados e provas  |  Índice

## Evidência anterior e limites

Inventário R3 v6, 31/12/2026: R1 46 unitarios (30+16),12 UI novas,200 estudos (4 cenarios x50 seeds compartilhadas), display-list/PostScript; manifest 39 arquivos+manifest

Estudo fatorial benigno sintetico; intervalos condicionais e 50 seeds compartilhadas; sem sinergia empirica universal, causalidade externa ou instalacao.

Manifesto público potencial: fonte local verificada arquivo por arquivo; ZIP do inventário apenas metadata Library..

## Publicação e dependências

Esta seleção preserva apenas fontes textuais próprias revisadas, testes e fixtures sintéticas identificadas. Exclui executáveis, imagens, dados privados, capturas, provas locais, backups e fornecedores com aprovação pública pendente. Não equivale ao pacote executável completo; executar apenas em ambiente de desenvolvimento auditado. Nenhuma nova suíte foi executada nesta triagem.

## R2 — replicação consultiva e execução pública independente
A seleção pública não inclui METRON, VEREDITO ou HEUREKA. Nesta versão, média/desvio
amostral, Benjamini–Hochberg e RMSE são calculados por implementação própria local
quando os fornecedores não estão presentes; o campo `numeric_backend` explicita o caminho.
As funções do fornecedor original continuam usadas quando disponíveis. A validação local
não homologa nem redistribui aqueles motores; recibos antigos com backend diferente
podem exigir o ambiente original para replay exato.

Na terceira bancada, execute estudo aceito, escolha 2–50 sementes adicionais e
**Replicar receita sintética**. O lote repete a receita sem mudar parâmetros, guarda
cada seed e hash de estudo/análise, resumo de estimativas, classificação, intervalos
estimáveis e quantos contêm o efeito conhecido injetado. Não agrega p-valores nem
infere poder geral ou efeito externo; contagem de cobertura usa apenas sementes
declaradas. Não trata ausência de intervalo como falha ou sucesso empírico.
**Exportar lote verificado** repete a receita para conferir o recibo e não sobrescreve
arquivos. O resultado original permanece separado.
Testes: `python -m unittest discover -s tests -q`, `python qa.py`; smoke Windows Tk
(`PYTHONPATH=.`): `python tests/smoke_replications_r2.py`.
