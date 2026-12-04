# FLOW-INVENTARIO

Aplicativo portable para Windows com interface TRT13 em azul escuro/neon. Escolha o setor, inicie a coleta padrão de CPU, até três monitores e impressora; o programa cria a pasta do setor e salva `<TOMBO_CPU>.txt` em `C:\INVENTARIO TRT13`. A opção **Consultar PC por tombamento** localiza inventários salvos para conferência manual; não consulta nem valida sistemas externos.

Execute `inventario.py` com Python para desenvolvimento. O GitHub Actions compila o executável portable automaticamente a cada push em `main` ou `master`. Baixe `inventario.exe` em [Releases](https://github.com/Diogojunior2025jpa/FLOW-INVENTARIO/releases).