# FLOW-INVENTARIO

Aplicativo portable para Windows com interface TRT13 em azul escuro/neon. Escolha o setor, inicie a coleta padrão de CPU, até três monitores e impressora; o programa cria a pasta do setor e salva `<TOMBO_CPU>.txt` em `C:\INVENTARIO TRT13`. O mesmo conjunto de tombos é gravado na descrição do computador do Windows. O aplicativo solicita elevação UAC ao iniciar porque essa alteração exige privilégios de administrador.

A opção **Consultar PC por tombamento** localiza inventários salvos, lê a descrição atual do Windows e informa se ela corresponde à descrição registrada no TXT. A validação se limita ao computador local e aos arquivos de inventário acessíveis; não consulta sistemas externos.

Execute `inventario.py` com Python para desenvolvimento. O GitHub Actions compila o executável portable automaticamente a cada push em `main` ou `master`. Baixe `inventario.exe` em [Releases](https://github.com/Diogojunior2025jpa/FLOW-INVENTARIO/releases).