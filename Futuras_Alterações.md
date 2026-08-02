# 📑 LOG DE ALTERAÇÕES E BACKLOG TÉCNICO — GUARDIAN

Este documento registra as decisões arquiteturais, correções de segurança e especificações de novas funcionalidades a serem aplicadas no ecossistema do **Guardian**, organizadas em um backlog técnico para orientar os próximos passos de desenvolvimento.

---

## 1. Organização de Arquivos, Repositórios e DX (Developer Experience)

* **Status Atual:** A pasta `guardian-pwa` encontra-se temporariamente aninhada dentro de `guardian-backend` para maximizar o ganho de contexto da IA durante as fases iniciais. O framework *Impeccable AI* foi inicializado acidentalmente em ambos os níveis.
* **Ações Necessárias:**
  * **Desacoplamento de Diretórios:** Mover a pasta `guardian-pwa` para a raiz do diretório de trabalho principal, tornando-as pastas paralelas e independentes (repositórios separados no GitHub), conforme o planejamento original do Roadmap.
  * **Limpeza do `guardian-backend`:** Remover a pasta oculta `.impeccable/` e os arquivos de documentação visual (`DESIGN.md` e `PRODUCT.md`) que foram gerados por engano na raiz do backend. O backend em Python deve permanecer estritamente focado em regras de negócio e lógica de API.
  * **Consolidação no `guardian-pwa`:** Manter a instalação e os arquivos do *Impeccable AI* ativos exclusivamente no frontend, onde os tokens de design (família *Clarity Green*, escalas de cinza e elevações) guiarão a construção da interface.

---

## 2. Blindagem de Segurança e Arquitetura de Dados (Front-to-Back)

* **Status Atual:** O frontend (PWA) possui trechos de código com lógica de persistência e consultas executadas diretamente contra o banco de dados (Supabase client-side), o que expõe chaves e vulnerabilidades em ambiente de produção.
* **Ações Necessárias (Prioridade Crítica):**
  * **Revogação de Acessos Diretos:** Remover quaisquer credenciais com privilégios de escrita direta do código que roda no navegador do usuário. Toda e qualquer tabela sensível deve ser protegida por políticas rígidas de RLS (*Row Level Security*).
  * **Migração para Camada de API (FastAPI):** Reescrever os hooks e componentes de mutação de dados do frontend (como o `useOnboarding.js` e as telas de gerenciamento de catálogo). Em vez de chamarem o cliente do Supabase diretamente, eles passarão a disparar requisições HTTP seguras (`fetch`/`axios`) para o backend em Python.
  * **Centralização na Control Tower:** O `guardian-backend` assume o papel de único orquestrador. Ele recebe a requisição do frontend, valida a sessão e o tenant do usuário de forma segura, e realiza a operação no banco de dados utilizando a chave oculta de sistema (`service_role`).

---

## 3. Nova Funcionalidade: Engine de Venda de Mercadorias Pesadas / Fracionadas

* **Objetivo:** Permitir que pequenos mercados, hortifrútis ou açougues vendam produtos por peso de forma fluida e automática no WhatsApp, interpretando a digitação livre do consumidor (ex: *"quero 300g de tomate"*, *"me vê 2.5kg de alcatra"*).

### A. Modificação no Schema do Banco de Dados (`guardian-backend`)
Devem ser adicionados os seguintes campos na tabela de `produtos`:
* `unidade_medida`: *String* (Valores permitidos: `'unidade'`, `'kg'`, `'g'`).
* `preco_base_quilo`: *Numeric/Decimal* (Preço de referência para 1000g).
* `fracao_minima_venda`: *Numeric* (Ex: `0.1` para 100g ou `0.5` para 500g, usado para balizar incrementos e limites).

### B. Lógica de Captura e Processamento (Control Tower da IA)
1. **Parser de Linguagem Natural:** O prompt do orquestrador de IA será atualizado para extrair a intenção de peso e normalizá-la internamente para gramas (ex: *"dois quilos e meio"* ➡️ `2500`).
2. **Cálculo Rígido em Python:** Para mitigar alucinações da IA, o valor do item será calculado estritamente no backend usando a fórmula:
   $$\text{Preço do Item} = \left( \frac{\text{Gramas Digitadas}}{1000} \right) \times \text{Preço Base por Quilo}$$

### C. Experiência de Interface no WhatsApp (UX de Texto)
O fechamento do carrinho gerará um sumário elegante e o código Pix no próprio chat do cliente, mantendo o usuário 100% dentro do WhatsApp:
> **Seu Pedido Cadastrado:**
> 🍅 Tomate Italiano (300g) — R$ 2,40 *(Preço base: R$ 8,00/kg)*
> 🍗 Alcatra (1.5kg) — R$ 67,50 *(Preço base: R$ 45,00/kg)*
> **Total: R$ 69,90**

### D. Exibição no Painel do Dono (PWA - Princípios Impeccable)
* Assim que o webhook do Mercado Pago confirmar o Pix, o pedido acende em tempo real na tela do comerciante.
* O layout aplicará o princípio *Trust through polish* para destacar com alta legibilidade o peso exato solicitado, acelerando o processo físico de pesagem, embalagem e expedição.


01- Tirar o impeccable do guardian-backend e deixar apenas no guardian-pwa.
02- Separa em duas pastas o projeto guardian-backend e guardian-pwa.
03- Colocar o backend como rota intermediaria entre o cliente e o banco de dados para deixar o acesso ao banco de dados por parte do back-end apenas.
04- Adicionar a nova funcionalidade de vender o produto pelo peso dele.
05- Após isso, criar as rotas do pwa.

06- Degubar e resolver o erro de criação até consiseguir criar, normalmente.
07- Corrigir o layout da criação de itens lá no catalogo.