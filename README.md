# PetGestão

Sistema web de gestão para ONGs e protetores de animais, feito em **Django (Django Templates)**.
Módulos: Dashboard, Animais, PetCare (saúde), AjudaPet (estoque e doações), VoluntPet (voluntários),
Lar Temporário, Relatórios (com CSV), Perfil e Organizações (administrador da plataforma). Há também uma API REST (somente sessão) documentada em `/api/docs/`.

## Como rodar (desenvolvimento)

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # Windows: copy .env.example .env
python manage.py migrate
python manage.py popular_demo --senha "SuaSenhaDemo@123"   # dados de exemplo (opcional)
python manage.py runserver
```

Acesse http://127.0.0.1:8000/

Usuários criados pelo `popular_demo` (use a senha que você informou):

| Perfil | Login |
|---|---|
| Admin da plataforma | admin@petgestao.local |
| ONG "Patas Amigas" (responsável) | ong@demo.com |
| Colaborador da mesma ONG | colaborador@demo.com |
| Outra ONG "Lar dos Bichos" | outra@demo.com |

> Já tinha um `db.sqlite3` antigo? Apague-o e rode `migrate` de novo: as migrações foram refeitas do zero.

## Testes

```bash
python manage.py test core
```

Cobrem login, cadastro, perfil, dashboard, CRUD de todos os módulos, regras de estoque e de lar temporário, ViaCEP (com simulação), API e **isolamento entre ONGs**.

## Regras importantes

- Cada ONG só vê e altera os próprios dados (`core/escopo.py`). O administrador da plataforma vê tudo.
- Estoque: a saída não pode passar do saldo; produto com movimentações não é excluído.
- Lar temporário: respeita capacidade, lar inativo não recebe animal, um acolhimento ativo por animal; a situação do animal é sincronizada automaticamente.
- CEP: o formulário preenche rua/bairro/cidade/UF pelo ViaCEP (consulta feita no servidor, com limite por IP).
- Cadastro de colaborador por **código de convite** da ONG (tentativas limitadas por IP).

## Produção

Variáveis de ambiente (veja `.env.example`):

```
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=<chave longa e aleatória>
DJANGO_ALLOWED_HOSTS=seudominio.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://seudominio.com
```

```bash
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn config.wsgi
```

Gerar uma chave: `python -c "import secrets; print(secrets.token_urlsafe(60))"`

## Segurança: ação necessária

A `SECRET_KEY` que estava no repositório antigo ficou pública no histórico do Git. **Considere-a comprometida**: gere uma nova, use só por variável de ambiente e nunca faça commit do `.env`.

## Estrutura

`config/` configurações · `core/` escopo, CRUD genérico, formulários base, validadores · `contas/` login, cadastro, perfil, dashboard · `organizacoes/` · `animais/` · `petcare/` · `ajudapet/` · `voluntpet/` · `lar_temporario/` · `relatorios/` · `api/` · `templates/` · `static/` · `docs/` (diagramas e visão do projeto)
