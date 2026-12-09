# Rede Imobiliária — MVP

Plataforma experimental de cooperação imobiliária para venda e locação, com ofertas, demandas, oportunidades e parcerias simuladas.

## Executar

Requer Python 3.10+. Execute `python server.py` e abra `http://127.0.0.1:8000`.

O frontend usa **dados fictícios** e `localStorage`; não há autenticação real, isolamento seguro de dados, nem contratos juridicamente válidos. **Não publique esse protótipo como serviço comercial.**

## Aurora (integração experimental)

`GET /api/health`: status local.

`POST /api/interpret` com JSON `{"text":"Casa em Sorriso até 900 mil"}`: repassa uma solicitação ao endpoint configurado em `AURORA_URL` (URL completa), usando opcionalmente `AURORA_KEY` como Bearer token.

O contrato de requisição com a Aurora ainda é provisório, e a interface não chama esse endpoint. Não envie dados pessoais nesta fase.

## Próximos passos

- Migrar dados para PostgreSQL, implementar login e autorização no backend.
- Implementar matching e parcerias validadas no servidor.
- Criar chat protegido, trilha de auditoria, testes automatizados e implantação.
- Integrar a Aurora depois de estabilizado seu contrato de API.

Desenvolvimento SentryA — demonstração técnica, nome provisório.
