# MMLab

A página de produção atende em https://mmlab.farmacia.ufmg.br/. O único arquivo
publicado a partir do repositório público `suportefafar/mmlab` é o `index.html`
da ponta da branch `main`. O deploy lê o blob diretamente do Git. A configuração,
o Dockerfile e o scanner vêm do Olympus. A rota TLS vem do repositório
`reverse-proxy`.

A cada dois minutos, o timer `olympus-mmlab-sync.timer` verifica a branch. Cada
versão da imagem registra o SHA do commit. A publicação exige validação do Nginx
e aprovação do Trivy para CVEs HIGH e CRITICAL. Depois da troca, a verificação
compara o SHA-256 dos bytes recebidos via HTTPS pelo Caddy com o do arquivo
publicado. Uma falha restaura a última imagem saudável. O timer diário
`olympus-mmlab-scan.timer` verifica a imagem em execução. Os relatórios e falhas
ficam no journal dos dois serviços.

A página pode usar as fontes Google já presentes, imagens incorporadas e seus
scripts inline, autorizados por hash na CSP a cada versão. Mudanças que exijam
outros recursos externos precisam de revisão da política neste diretório.
O container usa uma rede interna em modo isolado, compartilhada com o Caddy,
com usuário sem privilégios, raiz somente leitura e sem portas publicadas.
O projeto Compose `olympus-mmlab` tem ciclo de deploy próprio para manter o
proxy fora das trocas de conteúdo.

Operações de infraestrutura após publicar os commits no Olympus e no proxy:

```sh
./olymctl prod --remote up mmlab --prepare-only
./olymctl prod --remote up mmlab
./olymctl prod --remote mmlab-status
```

A primeira ativação valida a configuração e recria somente o container Caddy
para conectar a rede dedicada. As atualizações do HTML passam pelo timer.
Para desfazer uma mudança de conteúdo, reverta o commit na `main` do MMLab.
Para investigar falhas de publicação ou CVEs, consulte no host o journal de
`olympus-mmlab-sync.service` e `olympus-mmlab-scan.service`.
