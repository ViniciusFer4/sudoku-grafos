# Sudoku e coloração de grafos

Atividade 4 – Teoria dos Grafos. O Sudoku 9×9 é modelado como um grafo de 81 vértices e 810 arestas e resolvido com um algoritmo de coloração (DSATUR + backtracking). A interface web funciona no computador e no celular.

## Como executar no computador

```bash
pip install -r requirements.txt
streamlit run app.py
```

O navegador abre em `http://localhost:8501`.

## Arquivos

| Arquivo | O que faz |
|---|---|
| `app.py` | Interface (Streamlit): gerar tabuleiro, jogar, resolver, ver o grafo, comparar algoritmos |
| `coloracao.py` | Grafo do Sudoku, algoritmos de coloração, gerador de tabuleiros e validação |
| `requirements.txt` | Bibliotecas usadas |

## Funcionalidades

- Escolha de 17 a 81 pistas e geração de tabuleiro válido com pistas aleatórias
- Resolução por coloração de grafos, com tempo, tentativas e retrocessos
- Pistas, números do algoritmo e jogadas do usuário com cores diferentes
- Passo a passo da coloração, grafo desenhado com NetworkX/Matplotlib
- Jogo manual com detecção de conflitos e dicas
- Verificação de unicidade da solução
- Comparação entre DSATUR + backtracking, backtracking sequencial e DSATUR guloso
