# PC Builder — jogo de montagem de computador

Protótipo em Unity 2D: o jogador destrava um encaixe, arrasta o componente
até o lugar certo e a trava fecha sozinha. A ideia é expandir esse mesmo
padrão (trava → arrastar → encaixar) para RAM, CPU, GPU, SSD, PSU, cabos e,
por fim, o gabinete e o sistema operacional.

## Requisitos

- Unity Hub e Unity Editor **6000.5.6f1** (Unity 6) — já detectados
  instalados nesta máquina, então o projeto foi configurado pra essa
  versão exata.
- Não precisa de template especial: os pacotes necessários (2D Sprite,
  UGUI, TextMeshPro etc.) já estão listados em `Packages/manifest.json` e
  o Unity resolve tudo sozinho na primeira abertura.

## Como abrir

1. Abra o Unity Hub → **Add** → selecione a pasta deste repositório.
2. Abra o projeto. O Unity vai importar os pacotes na primeira vez (demora
   um pouco).
3. Crie uma cena nova em `Assets/Scenes` (`File > New Scene`, template 2D)
   e salve como `Assets/Scenes/Bancada.unity`.

## O que já existe

Em `Assets/Scripts/PCBuilder/`:

| Script | Função |
|---|---|
| `ComponentType.cs` | Enum dos tipos de componente (RAM, CPU, GPU, SSD, PSU, Motherboard, Cable). |
| `LatchController.cs` | Trava de um slot. Começa fechada; clique do jogador abre/fecha (animação de rotação); o `ComponentSlot` a fecha sozinho ao inserir a peça. |
| `ComponentSlot.cs` | Um encaixe na placa-mãe. Só aceita o `ComponentType` configurado, e só se a trava (quando exigida) estiver aberta. |
| `DraggableComponent.cs` | A peça arrastável. Clicar e arrastar move a peça; ao soltar, se estiver sobre um slot válido, encaixa e trava; senão, volta animado para a posição original (bandeja). |
| `BuildManager.cs` | Acompanha todos os `ComponentSlot` da cena e dispara `OnBuildComplete` quando todos estiverem preenchidos. |

Nenhuma arte está incluída — use retângulos coloridos (Sprite padrão
`Square`/`Knob` do Unity) como placeholder até ter os assets finais.

## Passo a passo: montar a cena de teste (só RAM)

1. **Câmera**: selecione a `Main Camera` e marque **Orthographic**.

2. **Placa-mãe (fundo)**: crie um `GameObject > 2D Object > Sprite`,
   renomeie para `Motherboard`, use um sprite retangular como placeholder.

3. **Slot da RAM**:
   - Crie um `GameObject` vazio filho de `Motherboard`, renomeie para
     `RAM_Slot`.
   - Adicione um `Box Collider 2D` e marque **Is Trigger**.
   - Adicione o componente `Component Slot`:
     - `Accepted Type` = `RAM`
     - `Requires Latch` = ✓
     - `Snap Point`: crie um filho vazio `SnapPoint` posicionado onde a
       RAM deve encaixar, e arraste-o pro campo.
     - `Latch`: veja o próximo passo.

4. **Trava da RAM**:
   - Crie um `Sprite` filho de `RAM_Slot`, renomeie `Latch_Visual`
     (um retângulo fino, posicionado na ponta do slot, pivot na base
     para a rotação parecer um "clique" de trava).
   - Adicione um `Box Collider 2D` (sem trigger, para receber clique).
   - Adicione o componente `Latch Controller`.
   - Arraste esse objeto para o campo `Latch` do `ComponentSlot` do
     passo anterior.

5. **Pente de RAM (arrastável)**:
   - Crie um `Sprite` fora da placa-mãe (numa "bandeja" ao lado),
     renomeie `RAM_Piece`.
   - Adicione um `Box Collider 2D`.
   - Adicione o componente `Draggable Component`, `Type` = `RAM`.

6. **Build Manager**: crie um `GameObject` vazio `BuildManager` e
   adicione o componente `Build Manager`.

7. Dê Play. Clique na trava (`Latch_Visual`) para abrir, arraste
   `RAM_Piece` até o slot — se a trava estiver aberta, a peça encaixa e a
   trava fecha sozinha. Se você soltar a peça com a trava fechada, ela
   volta pra bandeja.

## Roteiro dos próximos componentes

- **CPU**: mesma base de `ComponentSlot` + `LatchController` (a alavanca do
  soquete), mas com checagem extra de orientação/alinhamento antes de
  aceitar o encaixe (ex: comparar rotação da peça com a do slot).
- **GPU / SSD / cabos**: reaproveitam `DraggableComponent` +
  `ComponentSlot`; PSU e cabos podem não precisar de `LatchController`
  (`Requires Latch` = desmarcado).
- **Organizar o gabinete**: fase separada, provavelmente arrastar as peças
  já montadas (placa-mãe montada como uma unidade) para dentro do gabinete,
  roteamento de cabos como puzzle à parte.
- **Sistema operacional**: minigame separado (simulação de instalação:
  barra de progresso, telas de configuração), desacoplado do sistema de
  encaixe físico.
- Ordem obrigatória de montagem (ex: exigir RAM antes de fechar o
  gabinete) pode entrar depois no `BuildManager`, com uma lista de etapas.
