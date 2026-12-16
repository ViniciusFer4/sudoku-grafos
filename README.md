# Sudoku e coloração de grafos

Atividade 4 – Teoria dos Grafos. O Sudoku 9×9 é modelado como um grafo de 81 vértices e 810 arestas e resolvido por um algoritmo de coloração (DSATUR + backtracking). A interface é um tabuleiro clicável que funciona no computador e no celular.

## Como executar no computador

```bash
pip install -r requirements.txt
streamlit run app.py
```

O navegador abre em `http://localhost:8501`.

## Estrutura

| Arquivo | O que faz |
|---|---|
| `app.py` | Ponto de entrada (Streamlit): liga a interface aos algoritmos |
| `coloracao.py` | Grafo do Sudoku, algoritmos de coloração, geração de tabuleiros, dicas e validação |
| `grafo_viz.py` | Figura do grafo com NetworkX e Matplotlib |
| `componente/index.html` | Interface (HTML/CSS/JavaScript): tabuleiro, teclado numérico, grafo interativo |
| `icone.png` | Ícone da aba do navegador |
| `requirements.txt` | Bibliotecas Python usadas |

## Funcionalidades

- Escolha de 17 a 81 pistas, com opção de garantir solução única
- Clique na célula, teclado numérico na tela e teclado do computador, anotações, desfazer/refazer, cronômetro, pausa e dicas
- Resolução por coloração de grafos, com tempo, tentativas e retrocessos
- Passo a passo animado e visão "colorir pelo número"
- Grafo interativo (disposição em tabuleiro ou circular) e figura gerada com NetworkX/Matplotlib
- Verificação de unicidade da solução
- Comparação entre DSATUR + backtracking, backtracking sequencial e DSATUR guloso

## Atalhos do teclado

`1`–`9` preenche · `Shift`+número anota · `N` ou `Espaço` alterna anotações · setas movem · `Backspace` apaga · `Ctrl+Z` / `Ctrl+Y` desfaz e refaz · `H` pede dica
