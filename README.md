<div align="center">
 
# PetGestão
 
[![Status](https://img.shields.io/badge/status-[em_desenvolvimento]-yellow)]()
[![Versão](https://img.shields.io/badge/versão-[0.1.0]-blue)]()
[![Licença](https://img.shields.io/badge/licença-[acadêmica]-lightgrey)]()
 
**Instituição:** CEUB · **Curso:** ADS · **Disciplina:** Desenvolvimento Web · **Turma/Semestre:** 2026.02 · **Professor:** Felippe Pires Ferreira
 
</div>
 
> **Logotipo / assinatura visual:** [inserir `images/logo-petgestao.png` quando a identidade visual estiver pronta]
 
 
## Sumário
 
- [1. Descrição do projeto](#1-descrição-do-projeto)
- [2. Funcionalidades](#2-funcionalidades)
- [3. Demonstração](#3-demonstração)
- [4. Tecnologias utilizadas](#4-tecnologias-utilizadas)
- [5. Arquitetura](#5-arquitetura)
- [6. Organização dos diretórios](#6-organização-dos-diretórios)
- [7. Participantes](#7-participantes)
- [8. Como executar](#8-como-executar)
- [9. Configuração](#9-configuração)
- [10. Testes](#10-testes)
- [11. Uso de inteligência artificial](#11-uso-de-inteligência-artificial)
- [12. Contribuição e fluxo de trabalho](#12-contribuição-e-fluxo-de-trabalho)
- [13. Histórico de versões](#13-histórico-de-versões)
- [14. Limitações e próximos passos](#14-limitações-e-próximos-passos)
- [15. Licença, referências e contato](#15-licença-referências-e-contato)
 
 
## 1. Descrição do projeto
 
O **PetGestão** é um sistema web de gerenciamento e organização para ONGs e protetores independentes de animais. Ele reúne em um só ambiente informações sobre os animais, cuidados com a saúde, doações recebidas, voluntários e lares temporários.
 
Organizações de proteção animal costumam controlar essas informações em planilhas, anotações e ferramentas separadas, o que dificulta o acompanhamento. O PetGestão oferece um painel administrativo para cada organização cadastrada, no qual os dados podem ser registrados, consultados e gerenciados de forma mais organizada.
 
O projeto é independente do **Adote.Anim**, plataforma voltada à divulgação de animais para adoção. Os dois sistemas poderão ser usados em conjunto, mas um não depende do outro para funcionar.
 
O sistema é feito em **Django (Django Templates)** e tem os módulos: Dashboard, Animais, PetCare (saúde), AjudaPet (estoque e doações), VoluntPet (voluntários), Lar Temporário, Relatórios (com CSV), Perfil e Organizações (administrador da plataforma). Há também uma API REST (somente sessão) documentada em `/api/docs/`.
 
### Objetivos
 
- **Objetivo geral:** desenvolver uma plataforma web que auxilie ONGs e protetores independentes na administração de suas atividades de proteção animal.
- **Objetivos específicos:**
  - Centralizar o cadastro dos animais para uso em todos os módulos;
  - Registrar e consultar os cuidados de saúde dos animais (PetCare);
  - Controlar doações e estoque de produtos (AjudaPet);
  - Organizar voluntários e suas tarefas (VoluntPet);
  - Acompanhar os animais em lares temporários (Lar Temporário);
  - Oferecer busca, relatórios e uma API REST própria.
 
### Público-alvo
 
- ONGs de proteção animal;
- Abrigos e instituições de acolhimento;
- Protetores independentes;
- Organizações que realizam resgates e cuidados de animais.
 
 
 
## 2. Funcionalidades
 
| Funcionalidade | Descrição | Status |
|---|---|---|
| Autenticação e perfis de acesso | Login e logout; perfis de administrador da plataforma e responsável pela ONG; cada organização acessa apenas os seus dados. | Planejada |
| Painel administrativo | Visão geral da organização: animais, vacinações pendentes, voluntários, doações e estoque. | Planejada |
| Animais | Cadastro centralizado, consulta, edição e exclusão. | Planejada |
| PetCare | Vacinas, consultas veterinárias, medicamentos e datas de retorno. | Planejada |
| AjudaPet | Doadores, doações financeiras e de materiais, entrada e saída de estoque, estoque baixo. | Planejada |
| VoluntPet | Cadastro de voluntários, habilidades, disponibilidade e tarefas. | Planejada |
| Lar Temporário | Pessoas acolhedoras, animais acolhidos, datas e situação do acolhimento. | Planejada |
| Busca | Pesquisa de animais, doações, voluntários e outros registros. | Planejada |
| Relatórios | Relatório com dados consolidados, visualizável e exportável ou imprimível. | Planejada |
| API REST própria | Disponibilização de dados selecionados dos animais em JSON. | Planejada |
| Consulta de CEP (ViaCEP) | Preenchimento automático de endereço no cadastro de organizações e lares temporários. | Planejada |
 
### Requisitos não funcionais
 
- **Segurança:** autenticação, controle de permissões, proteção das informações e HTTPS em produção.
- **Usabilidade:** interface responsiva para computador e celular.
- **Usabilidade:** interface responsiva para computador e celular; relatórios imprimíveis.
- **Disponibilidade:** aplicação publicada em URL pública durante o período de avaliação.
 
### Regras importantes
 
- Cada ONG só vê e altera os próprios dados (`core/escopo.py`). O administrador da plataforma vê tudo.
- Estoque: a saída não pode passar do saldo; produto com movimentações não é excluído.
- Lar temporário: respeita capacidade, lar inativo não recebe animal, um acolhimento ativo por animal; a situação do animal é sincronizada automaticamente.
- CEP: o formulário preenche rua/bairro/cidade/UF pelo ViaCEP (consulta feita no servidor, com limite por IP).
- Cadastro de colaborador por **código de convite** da ONG (tentativas limitadas por IP).
 
## 3. Demonstração
 
*Capturas de tela e protótipos serão adicionados quando disponíveis.*
 
| Tela | Descrição |
|---|---|
| [Login] | [descrição] |
| [Painel] | [descrição] |
 
**Protótipo:** [link do Figma ou outra ferramenta]  
**Vídeo de demonstração:** [URL, quando houver]
 
 
## 4. Tecnologias utilizadas
 
| Camada | Tecnologia | Versão |
|---|---|---|
| Linguagem | Python | 3.12 ou superior (testado com 3.13) |
| Backend | Django | 6.1.3 |
| API | Django REST Framework | 3.18.3 |
| Documentação da API | drf-spectacular (Swagger/OpenAPI) | 0.30.0 |
| Frontend | HTML5, CSS3 e JavaScript (Django Templates) | — |
| Banco de dados | SQLite (desenvolvimento) | nativo do Python |
| API externa | ViaCEP | — |
| Versionamento | Git e GitHub | — |
| Outras ferramentas | [Ex.: Figma, draw.io, Postman] | — |
 
 
## 5. Arquitetura
 
[Descrever a arquitetura após a conclusão do documento em `docs/arquitetura/`: camadas, componentes e fluxo de dados.]
 
```text
[Usuário] → [Interface (Django Templates)] → [Backend Django / API REST] → [Banco de dados]
                                                     ↓
                                              [API externa: ViaCEP]
```
 
**Decisões relevantes:** [preencher conforme o documento de arquitetura]
 
### Endpoints principais
 
Todas as rotas exigem login (autenticação por sessão) e retornam JSON paginado (10 itens por página). Cada organização só acessa os próprios registros.
 
Recursos disponíveis: `animais`, `registros-saude`, `voluntarios`, `lares-temporarios`, `acolhimentos` e `organizacoes`.
 
| Método | Rota | Descrição |
| --- | --- | --- |
| `GET` | `/api/{recurso}/` | Listar registros (aceita filtros, ex.: `/api/animais/?especie=gato`) |
| `POST` | `/api/{recurso}/` | Criar um registro |
| `GET` | `/api/{recurso}/{id}/` | Obter um registro |
| `PUT` / `PATCH` | `/api/{recurso}/{id}/` | Atualizar um registro (completo / parcial) |
| `DELETE` | `/api/{recurso}/{id}/` | Remover um registro (exceto `organizacoes`) |
| `GET` | `/api/eu/` | Dados do usuário logado |
| `GET` | `/api/cep/{cep}/` | Consulta de endereço pelo ViaCEP |
 
**Documentação completa da API:** [http://127.0.0.1:8000/api/docs/](http://127.0.0.1:8000/api/docs/) (Swagger, com o servidor rodando e após o login)
 
 
## 6. Organização dos diretórios
 
```text
.
├── README.md                 # Documentação principal do projeto
├── .env.example              # Modelo de variáveis de ambiente (sem segredos)
├── requirements.txt          # Dependências do projeto
├── manage.py                 # Inicialização do Django
├── docs/                     # Documentação e artefatos técnicos
│   ├── README.pdf            # Índice da pasta docs/
│   ├── modelagem/
│   │   ├── casos-de-uso/
│   │   │   └── especificacoes-casos-de-uso.pdf
│   │   ├── classes/
│   │   │   └── diagrama-de-classes.pdf
│   │   └── banco-de-dados/
│   │       ├── diagrama-er.pdf
│   │       └── modelo-logico.pdf
│   ├── visao/
│   ├── arquitetura/
│   ├── api/
│   ├── prototipos/
│   ├── planejamento/
│   └── seguranca/
├── images/                   # Figuras da documentação geral
├── config/                   # Configurações do Django (settings, urls)
├── core/                     # Escopo por ONG, CRUD genérico, formulários base, validadores e testes
├── contas/                   # Login, cadastro, perfil e dashboard
├── organizacoes/             # Organizações (ONGs e protetores)
├── animais/                  # Cadastro de animais
├── petcare/                  # Cuidados de saúde
├── ajudapet/                 # Doações e estoque
├── voluntpet/                # Voluntários
├── lar_temporario/           # Lares temporários e acolhimentos
├── relatorios/               # Relatórios e exportação CSV
├── api/                      # API REST (Django REST Framework)
├── templates/                # Templates HTML compartilhados
└── static/                   # CSS, JavaScript e imagens da interface
```
 
| Diretório / arquivo | Função |
|---|---|
| `README.md` | Apresentação do projeto e guia de navegação. |
| `.env.example` | Lista das variáveis necessárias, sem credenciais reais. |
| `docs/` | Documentação e diagramas das Fases 1 e 2. |
| `docs/modelagem/` | Casos de uso, classes e modelo de dados. |
| `images/` | Logotipo e imagens usadas na documentação geral. |
| `config/` | Configurações do projeto Django. |
| `core/` | Escopo por ONG, CRUD genérico, formulários base, validadores e testes automatizados (`core/tests/`). |
| `contas/` | Login, cadastro, perfil e dashboard. |
| `organizacoes/`, `animais/`, `petcare/`, `ajudapet/`, `voluntpet/`, `lar_temporario/`, `relatorios/` | Um app Django por módulo do sistema. |
| `api/` | API REST e serializers. |
| `templates/` e `static/` | Interface do sistema (HTML, CSS e JavaScript). |
 
 
 
## 7. Participantes
 
| Nome | Matrícula | Função no projeto |
|---|---|---|
| Isadora | 22505955 | Frontend — desenvolvimento da interface e integração com o backend. |
| Renata | 22507707 | Backend — desenvolvimento da aplicação Django, regras de negócio, banco de dados e API. |
 
**Professor responsável:** Felippe Pires Ferreira
 
 
## 8. Como executar
 
### Pré-requisitos
 
- Git;
- Python 3.12 ou superior;
- Nenhum banco de dados precisa ser instalado: o projeto usa SQLite, que já vem com o Python.
 
### Instalação e execução
 
```bash
# 1. Clonar o repositório
git clone https://github.com/IsaFernandes02/PetGestao.git
cd PetGestao
 
# 2. Criar e ativar o ambiente virtual
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
 
# 3. Instalar dependências
pip install -r requirements.txt
 
# 4. Configurar variáveis de ambiente
cp .env.example .env            # Windows: copy .env.example .env
# para rodar localmente, os valores padrão do .env.example já funcionam
 
# 5. Criar as tabelas do banco
python manage.py migrate
 
# 6. Criar dados e usuários de demonstração
python manage.py popular_demo --senha "Demo@123"
 
# 7. Executar a aplicação
python manage.py runserver
```
 
**Acesso local:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
 
### Contas de demonstração
 
Criadas pelo comando `popular_demo`. O login é feito pelo **e-mail**, e a senha é a informada em `--senha` (no exemplo acima, `Demo@123`). São dados fictícios.
 
| Perfil | Login | O que acessa |
|---|---|---|
| Administrador da plataforma | `admin@petgestao.local` | Todas as organizações e o painel `/admin/` do Django |
| ONG "Patas Amigas" (responsável) | `ong@demo.com` | Somente os dados da própria ONG |
| Colaborador da "Patas Amigas" | `colaborador@demo.com` | Somente os dados da própria ONG |
| ONG "Lar dos Bichos" (responsável) | `outra@demo.com` | Somente os dados da própria ONG |
 
> Já tinha um `db.sqlite3` antigo? Apague-o e rode `migrate` de novo: as migrações foram refeitas do zero. O mesmo vale se o comando informar que os dados de demonstração já existem e a senha não funcionar: apague o `db.sqlite3` e repita os passos 5 e 6. Se preferir criar apenas um administrador, sem dados de exemplo, use `python manage.py createsuperuser`.
 
### Endereços úteis
 
| Endereço | Descrição |
|---|---|
| [http://127.0.0.1:8000/](http://127.0.0.1:8000/) | Sistema (login e painel) |
| [http://127.0.0.1:8000/api/docs/](http://127.0.0.1:8000/api/docs/) | Documentação interativa da API (Swagger) |
| [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/) | Administração do Django (somente administrador) |
 
### Implantação
 
Em produção, defina as variáveis da seção [9. Configuração](#9-configuração) com `DJANGO_DEBUG=False` e execute:
 
```bash
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn config.wsgi
```
 
- **Ambiente:** [serviço de hospedagem]
- **URL de produção:** [https://...]
- **Documentação da API:** [https://.../api/docs/]
- **Conta de teste:** ver [Contas de demonstração](#contas-de-demonstração)
 
 
## 9. Configuração
 
| Variável | Obrigatória | Descrição | Exemplo |
|---|---|---|---|
| `DJANGO_SECRET_KEY` | Em produção | Chave secreta do Django. Em desenvolvimento, uma chave local é usada automaticamente. | `[gerar localmente]` |
| `DJANGO_DEBUG` | Não (padrão `True`) | Modo de depuração (`False` em produção). | `True` |
| `DJANGO_ALLOWED_HOSTS` | Em produção | Domínios permitidos, separados por vírgula. | `meu-app.exemplo.com` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Em produção | Origens HTTPS confiáveis. | `https://meu-app.exemplo.com` |
 
Para gerar uma chave secreta: `python -c "import secrets; print(secrets.token_urlsafe(60))"`
 
O banco de dados é o SQLite (arquivo `db.sqlite3`, criado pelo `migrate`), por isso não há variável de conexão. Credenciais reais devem ficar apenas no arquivo `.env`, que não é versionado.
 
### Segurança: ação necessária
 
A `SECRET_KEY` que estava no repositório antigo ficou pública no histórico do Git. **Considere-a comprometida**: gere uma nova, use só por variável de ambiente e nunca faça commit do `.env`.
 
 
## 10. Testes
 
```bash
python manage.py test          # todos os testes
python manage.py test core     # mesmo conjunto, chamando direto o app core
```
 
Cobrem login, cadastro, perfil, dashboard, CRUD de todos os módulos, regras de estoque e de lar temporário, ViaCEP (com simulação), API e **isolamento entre ONGs**.
 
| Tipo | Ferramenta | O que verifica |
|---|---|---|
| Automatizados | Django Test Framework (127 testes em `core/tests/`) | Login, cadastro, perfil, CRUD dos módulos, regras de estoque e de lar temporário, API e isolamento entre ONGs |
| Manuais | Roteiro em `tests/` ou `docs/` | [fluxos principais da interface] |
 
**Cobertura atual:** [não medida]
 
 
## 11. Uso de inteligência artificial
 
Este repositório segue a política de uso de IA da disciplina (semáforo pedagógico):
 
![Política de uso de IA — semáforo](images/semaforo.png)
 
| Situação | Significado |
| --- | --- |
| **Vermelho — uso proibido** | Atividades de autonomia intelectual (ex.: provas presenciais sem consulta). |
| **Amarelo — uso limitado** | IA pode ser ferramenta auxiliar, desde que haja declaração de uso. |
| **Verde — uso permitido** | Uso livre ao longo da atividade acadêmica. |
 
### Declaração de uso
 
*Preencha de forma honesta. Se não houve uso de IA, declare explicitamente.*
 
- **Houve uso de IA neste projeto?** Sim.
- **Ferramentas utilizadas:** Claude e ChatGPT.
- **Finalidade:** apoio na organização e revisão do README, esclarecimento de dúvidas, análise de materiais do projeto e auxílio técnico durante o desenvolvimento.
- **O que NÃO foi delegado à IA:** [ajustar conforme a realidade do grupo, respeitando as orientações da disciplina sobre elaboração das especificações, decisões do projeto e implementação].
 
 
## 12. Contribuição e fluxo de trabalho
 
### Branches
 
- `main`: versão estável para avaliação;
- `develop`: integração do grupo *(opcional)*;
- `feat/[nome]`: nova funcionalidade;
- `fix/[nome]`: correção de defeito;
- `docs/[nome]`: alterações só de documentação.
 
### Commits
 
Use mensagens curtas e no imperativo, por exemplo:
 
- `feat: adiciona cadastro de animais`
- `fix: corrige validação de data`
- `docs: atualiza instruções de execução`
 
### Passos sugeridos
 
1. Criar uma branch a partir de `main`.
2. Implementar e testar localmente.
3. Abrir um *pull request* para revisão da outra integrante.
4. Só então integrar à branch principal.
 
**Issues e quadro de tarefas:** [link do GitHub Projects ou similar]
 
 
## 13. Histórico de versões
 
| Versão | Data | Descrição |
|---|---|---|
| `0.0.1` | [2026-11-21] | Estrutura inicial do repositório. |
 
 
## 14. Limitações e próximos passos
 
### Problemas conhecidos
 
- [preencher ao longo do desenvolvimento]
 
### Roadmap
 
- [ ] Fase 1: documentação e arquitetura;
- [ ] Fase 2: implementação, publicação, segurança e apresentação.
 
**Fora do escopo inicial (versões futuras):**
 
- [ ] Notificações automáticas;
- [ ] Controle financeiro completo;
- [ ] Agendamento de consultas;
- [ ] Aplicativo para celular;
- [ ] Integração entre o PetGestão e o Adote.Anim por meio de APIs.
 
 
## 15. Licença, referências e contato
 
**Licença:** uso exclusivamente acadêmico.
 
Este material destina-se a fins educacionais.
 
### Documentação complementar
 
- **Índice da pasta `docs/`:** [`docs/README.pdf`](docs/README.pdf)
- **Apresentação:** [`docs/apresentacao.pdf`](docs/apresentacao.pdf)
- **Documento de visão:** `docs/visao/`
- **Casos de uso (diagrama + especificações):** [`docs/modelagem/casos-de-uso/especificacoes-casos-de-uso.pdf`](docs/modelagem/casos-de-uso/especificacoes-casos-de-uso.pdf) (`docs/modelagem/casos-de-uso/`)
- **Diagrama de classes:** [`docs/modelagem/classes/diagrama-de-classes.pdf`](docs/modelagem/classes/diagrama-de-classes.pdf) (`docs/modelagem/classes/`)
- **Modelo de dados (`docs/modelagem/banco-de-dados/`):**
  - Modelo conceitual (ER): [`docs/modelagem/banco-de-dados/diagrama-er.pdf`](docs/modelagem/banco-de-dados/diagrama-er.pdf)
  - Modelo lógico: [`docs/modelagem/banco-de-dados/modelo-logico.pdf`](docs/modelagem/banco-de-dados/modelo-logico.pdf)
- **Arquitetura:** `docs/arquitetura/`
- **Contrato da API e integração externa:** `docs/api/`
- **Protótipos e identidade visual:** `docs/prototipos/`
- **Planejamento:** `docs/planejamento/`
 
### Referências
 
- Django: [https://docs.djangoproject.com](https://docs.djangoproject.com)
- Django REST Framework: [https://www.django-rest-framework.org](https://www.django-rest-framework.org)
- ViaCEP: [https://viacep.com.br](https://viacep.com.br)
 
### Contato
 
Dúvidas sobre o projeto: [e-mail institucional do grupo ou issue no repositório]
 
**Agradecimentos:** Professor Felippe — Desenvolvimento Web.
 
