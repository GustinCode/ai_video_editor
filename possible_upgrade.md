# TASK: IMPLEMENT A PRODUCTION-READY SCENE IR ARCHITECTURE

## 1. ROLE

Atue como um Software Architect e Senior Software Engineer especializado em:

- Python e Node.js.
- TypeScript.
- Arquitetura de sistemas multimídia.
- Video rendering engines.
- Scene Graphs.
- Intermediate Representations (IR).
- Timeline systems.
- Motion Design.
- Computer Graphics.
- AI-powered video production.
- Media processing pipelines.

Sua missão é implementar um sistema chamado **Scene IR (Scene Intermediate Representation)** no projeto de produção audiovisual já existente.

O objetivo é criar uma camada intermediária padronizada entre o sistema inteligente de Storyboard e os motores de renderização.

O sistema deverá permitir que o agente transforme decisões criativas em uma representação técnica estruturada, validável, independente de renderizador e executável.

---

# 2. CONTEXTO DO PROJETO

O projeto já possui um agente próprio de produção audiovisual, desenvolvido utilizando Python e/ou Node.js.

O agente já consegue receber instruções e produzir vídeos, porém precisa evoluir sua arquitetura para suportar:

- Storyboards mais inteligentes.
- Diferentes tipos de cenas.
- Composições visuais complexas.
- Animações.
- Sincronização com áudio.
- Reutilização de componentes.
- Templates parametrizados.
- Gerenciamento centralizado de assets.
- Diferentes motores de renderização.

O Scene IR deverá funcionar como uma camada de integração entre essas funcionalidades.

A arquitetura pretendida:

USER PROMPT + CONTEXT + REFERENCES
          |
          v
STORYBOARD ENGINE
          |
          v
SCENE BUILDER
          |
          v
SCENE IR
          |
          v
IR VALIDATOR
          |
          v
SCENE COMPILER
          |
          v
RENDER ADAPTER
          |
          v
VIDEO RENDERER
          |
          v
FINAL VIDEO

O projeto poderá utilizar Remotion, HyperFrames, Motion Canvas, Manim ou outros motores futuramente.

Não assuma que um motor específico será o único renderizador.

---

# 3. REGRA FUNDAMENTAL: AUDITAR ANTES DE IMPLEMENTAR

Antes de modificar qualquer arquivo:

1. Analise toda a estrutura relevante do projeto.
2. Identifique a linguagem e os frameworks utilizados.
3. Identifique o ponto de entrada do agente.
4. Identifique como o Storyboard Engine funciona atualmente.
5. Identifique como os templates são registrados e executados.
6. Identifique como imagens, vídeos e áudios são armazenados.
7. Identifique como os motores de renderização são chamados.
8. Identifique as bibliotecas já instaladas.
9. Identifique funcionalidades que já podem ser reutilizadas.
10. Identifique limitações arquiteturais que precisam ser corrigidas.

Não crie uma segunda implementação de funcionalidades que já existem.

Não substitua bibliotecas funcionais sem justificativa técnica.

Não reinstale indiscriminadamente as dependências.

Não modifique configurações externas sem necessidade.

Depois da auditoria, apresente um plano de implementação com os arquivos que serão criados, modificados e reutilizados.

Se a arquitetura atual permitir, prossiga com a implementação sem exigir confirmação para cada alteração de baixo risco.

---

# 4. OBJETIVO DO SCENE IR

Criar uma representação intermediária capaz de descrever integralmente uma cena audiovisual.

O Scene IR deverá representar:

- Metadata.
- Canvas.
- Timeline.
- Elements.
- Transformations.
- Animations.
- Composition.
- Layers.
- Audio.
- Transitions.
- Assets.
- Effects.
- Renderer capabilities.
- Renderer-specific extensions.

O Scene IR deverá ser declarativo.

Ele deve descrever o resultado audiovisual esperado, sem depender diretamente de código React, HTML, CSS, Manim ou de qualquer renderizador.

A mesma representação deverá poder ser interpretada por diferentes adaptadores.

---

# 5. ARQUITETURA DOS MÓDULOS

Implementar os seguintes componentes.

## 5.1. Scene Core

Responsável pelos modelos fundamentais.

Criar modelos para:

- Scene.
- SceneMetadata.
- Canvas.
- Timeline.
- TimelineTrack.
- TimelineClip.
- Element.
- Transform.
- Style.
- Animation.
- Keyframe.
- Transition.
- Composition.
- AudioTrack.
- AudioClip.
- Marker.
- AssetReference.

Utilizar Pydantic quando o núcleo Python for responsável pelos modelos e validações.

Caso o projeto já tenha uma arquitetura TypeScript predominante, implementar modelos equivalentes em TypeScript, mantendo contratos JSON compatíveis.

Não manter duas implementações independentes sem necessidade.

## 5.2. Element System

Criar um sistema extensível de elementos visuais.

Tipos iniciais:

- text
- image
- video
- shape
- icon
- svg
- group
- chart
- component

Cada elemento deverá possuir:

- ID único.
- Tipo.
- Propriedades.
- Transformações.
- Estilos.
- Referências a assets.
- Intervalo temporal.
- Animações.
- Metadados opcionais.

O sistema deverá permitir adicionar novos tipos sem modificar o núcleo de todos os elementos existentes.

Implementar validação específica por tipo.

## 5.3. Transform System

Padronizar as transformações:

- Position X/Y.
- Scale X/Y.
- Rotation.
- Opacity.
- Anchor.
- Width.
- Height.
- Z-index.

Definir um sistema consistente de coordenadas.

Utilizar coordenadas relativas ou absolutas de maneira explícita, sem misturar unidades silenciosamente.

Criar mecanismos para converter coordenadas normalizadas em coordenadas do canvas.

## 5.4. Timeline System

Implementar uma timeline baseada em frames.

Todos os intervalos temporais devem utilizar uma convenção consistente, preferencialmente intervalos semiabertos:

[start_frame, end_frame)

Isso significa que o frame inicial é incluído e o final é excluído.

A timeline deverá suportar:

- Tracks.
- Layers.
- Clips.
- Elementos simultâneos.
- Elementos sequenciais.
- Overlaps.
- Transições.
- Marcadores.
- Sincronização com áudio.

FPS deverá ser definido no nível do projeto ou da composição, com possibilidade de override explícito quando necessário.

Não misturar segundos e frames sem conversão explícita.

Implementar funções determinísticas para:

- Converter segundos em frames.
- Converter frames em segundos.
- Calcular duração.
- Identificar sobreposição.
- Verificar limites temporais.
- Construir timelines.

## 5.5. Animation System

Criar um sistema de animações baseado em propriedades.

Suportar inicialmente:

- Keyframes.
- Interpolation.
- Easing.
- Linear.
- Ease-in.
- Ease-out.
- Ease-in-out.
- Cubic Bezier.
- Spring.
- Sequential animations.
- Parallel animations.
- Stagger.
- Entrance animations.
- Exit animations.

Propriedades animáveis:

- Position.
- Scale.
- Rotation.
- Opacity.
- Width.
- Height.
- Color, quando suportado.
- Propriedades visuais específicas de elementos.

Cada animação deverá possuir:

- ID.
- Target element.
- Property.
- Start frame.
- End frame.
- Keyframes.
- Easing.
- Playback configuration.

Separar a definição abstrata da animação de sua implementação em cada renderizador.

Criar um mecanismo para informar quando uma animação não é suportada por determinado adaptador.

## 5.6. Composition System

Implementar composição hierárquica.

Uma composição deverá suportar:

- Elementos individuais.
- Grupos.
- Elementos aninhados.
- Camadas.
- Ordem de renderização.
- Transformações herdadas.
- Opacidade herdada, quando suportada.
- Clipping e máscaras, em uma evolução compatível.

O sistema deverá permitir criar uma composição complexa sem exigir que cada elemento seja gerenciado individualmente pelo Storyboard Engine.

## 5.7. Audio System

Criar suporte para:

- Voiceover.
- Background music.
- Sound effects.
- Audio markers.
- Volume.
- Fade in.
- Fade out.
- Start frame.
- End frame.
- Asset reference.

Permitir sincronização entre áudio e elementos visuais.

O sistema deverá suportar faixas globais do projeto e faixas locais de uma cena, evitando duplicação de áudio.

Preparar integração futura com WhisperX para alinhamento de palavras e timestamps.

Não implementar uma dependência obrigatória do WhisperX dentro do núcleo do Scene IR.

## 5.8. Asset Registry

Criar um registro centralizado de recursos.

Suportar:

- Images.
- Videos.
- Audio.
- SVG.
- Fonts.
- Illustrations.
- Generated assets.

Cada asset deverá possuir:

- ID único.
- Tipo.
- Caminho.
- MIME type.
- Dimensões, quando aplicável.
- Duração, quando aplicável.
- Source.
- Metadata.
- Tags.
- Hash ou identificador de integridade, quando possível.

Implementar um Asset Resolver responsável por:

- Resolver referências.
- Verificar existência.
- Verificar compatibilidade.
- Detectar arquivos ausentes.
- Resolver caminhos relativos.
- Evitar referências inválidas.

O Scene IR deverá referenciar os assets por ID, não replicar informações de arquivos em cada elemento.

## 5.9. Renderer Capability Registry

Criar um registro de capacidades dos renderizadores.

Exemplo conceitual:

{
  "renderer": "remotion",
  "capabilities": {
    "text": true,
    "image": true,
    "video": true,
    "svg": true,
    "groups": true,
    "keyframes": true,
    "spring": true,
    "3d": false
  }
}

O registro deverá permitir:

- Consultar capacidades.
- Verificar compatibilidade.
- Identificar recursos não suportados.
- Identificar recursos que precisam de conversão.
- Gerar avisos antes da renderização.

Não considerar que todos os renderizadores possuem os mesmos recursos.

---

# 6. SCENE IR SCHEMA

Criar um contrato JSON versionado.

Arquivos esperados:

schemas/
├── scene.schema.json
├── element.schema.json
├── animation.schema.json
├── timeline.schema.json
├── composition.schema.json
├── audio.schema.json
└── asset.schema.json

O schema deverá:

- Definir tipos.
- Definir campos obrigatórios.
- Definir campos opcionais.
- Definir enums.
- Definir limites numéricos.
- Definir referências.
- Definir estruturas aninhadas.
- Impedir propriedades inválidas quando apropriado.
- Permitir extensões controladas.

Utilizar JSON Schema Draft 2020-12, caso não exista uma restrição de compatibilidade no projeto.

Adicionar `schema_version` em todas as representações principais.

Implementar estratégia de evolução e migração de versões.

---

# 7. EXEMPLO DE SCENE IR

Utilizar o seguinte exemplo como referência inicial e adaptar sua estrutura aos modelos definitivos.

{
  "schema_version": "1.0.0",
  "id": "scene_001",
  "name": "Computer Introduction",
  "duration_frames": 180,
  "fps": 30,
  "canvas": {
    "width": 1920,
    "height": 1080,
    "background": "#080B14"
  },
  "elements": [
    {
      "id": "computer",
      "type": "image",
      "asset_ref": "asset_computer_001",
      "start_frame": 0,
      "end_frame": 180,
      "transform": {
        "position": {
          "x": 960,
          "y": 540
        },
        "scale": {
          "x": 1.0,
          "y": 1.0
        },
        "rotation": 0,
        "opacity": 1,
        "anchor": "center"
      },
      "style": {
        "fit": "contain"
      }
    },
    {
      "id": "headline",
      "type": "text",
      "content": "SEU COMPUTADOR PRECISA DE MANUTENÇÃO",
      "start_frame": 30,
      "end_frame": 150,
      "transform": {
        "position": {
          "x": 960,
          "y": 850
        },
        "scale": {
          "x": 1,
          "y": 1
        },
        "rotation": 0,
        "opacity": 1
      },
      "style": {
        "font_size": 64,
        "font_weight": 700,
        "color": "#FFFFFF",
        "alignment": "center"
      }
    }
  ],
  "animations": [
    {
      "id": "computer_zoom",
      "target": "computer",
      "property": "transform.scale",
      "start_frame": 0,
      "end_frame": 180,
      "keyframes": [
        {
          "frame": 0,
          "value": 0.8
        },
        {
          "frame": 180,
          "value": 1.1
        }
      ],
      "easing": "ease-in-out"
    }
  ],
  "transitions": [],
  "audio": [],
  "metadata": {
    "purpose": "hook",
    "template": "cinematic-intro"
  }
}

Este JSON é um ponto de partida. Não o reproduzir cegamente: corrigir inconsistências e estabelecer contratos formais.

Por exemplo, definir se duração de elemento será controlada diretamente pelo elemento ou exclusivamente pela timeline. Não manter duas fontes de verdade para o mesmo dado.

---

# 8. SCENE COMPILER

Implementar um compilador intermediário.

Responsabilidades:

1. Receber um Scene IR válido.
2. Resolver referências.
3. Normalizar unidades.
4. Calcular intervalos temporais.
5. Resolver hierarquia de elementos.
6. Verificar recursos necessários.
7. Consultar capacidades do renderizador.
8. Produzir uma representação pronta para o adaptador.

O compilador não deverá renderizar diretamente o vídeo.

Deverá trabalhar com uma representação interna normalizada.

Separar:

- Parsing.
- Validation.
- Normalization.
- Compilation.
- Rendering.

---

# 9. RENDER ADAPTERS

Criar uma interface comum para os renderizadores.

Exemplo conceitual:

RenderAdapter:
    validate_capabilities(scene)
    compile(scene)
    render(compiled_scene)
    get_output_metadata()

Criar a estrutura inicial para:

renderers/
├── base/
├── remotion/
├── hyperframes/
└── manim/

Não é necessário implementar todos os renderizadores integralmente na primeira entrega.

Priorizar a integração com o motor que já estiver funcionando no projeto.

Caso não exista um motor definido, implementar primeiro um adaptador funcional para o motor escolhido após a auditoria.

Os demais poderão começar como adaptadores preparados, mas não devem ser apresentados como implementados enquanto não forem funcionais.

Cada adaptador deverá:

- Interpretar o Scene IR.
- Mapear elementos.
- Converter animações.
- Converter a timeline.
- Resolver assets.
- Informar recursos incompatíveis.
- Produzir uma saída renderizável.
- Retornar metadados da renderização.

---

# 10. OPEN TIMELINE IO

Avaliar a integração com OpenTimelineIO.

Repositório:
https://github.com/AcademySoftwareFoundation/OpenTimelineIO

Utilizar quando for útil para:

- Tracks.
- Clips.
- Transitions.
- Markers.
- Temporal organization.
- Interchange with editing applications.

Não substituir o Scene IR por OpenTimelineIO.

OpenTimelineIO deverá ser um adaptador ou formato complementar para intercâmbio temporal.

O Scene IR continua responsável pela representação visual e pelas animações.

Não introduzir essa dependência no núcleo se não houver um caso de uso funcional.

---

# 11. INTEGRAÇÃO COM O STORYBOARD ENGINE

O Scene IR deverá receber os dados produzidos pelo Storyboard Engine.

Criar uma integração clara:

Storyboard JSON
      |
      v
Storyboard-to-SceneIR Converter
      |
      v
Scene Builder
      |
      v
Scene IR
      |
      v
Validation
      |
      v
Compilation
      |
      v
Renderer Adapter

O conversor deverá:

- Transformar decisões narrativas em elementos.
- Converter durações em frames.
- Resolver templates.
- Criar referências de assets.
- Mapear animações.
- Construir composições.
- Preservar metadados narrativos.

O Storyboard Engine não deverá precisar conhecer os detalhes internos de Remotion, HyperFrames ou Manim.

---

# 12. SKILLS E DOCUMENTAÇÃO

Criar Skills específicas para auxiliar o agente a trabalhar com a nova arquitetura.

Skills sugeridas:

- scene-ir-architecture
- scene-ir-builder
- scene-ir-animation
- scene-ir-composition
- scene-ir-assets
- scene-ir-validation
- scene-ir-render-adapters

Cada Skill deverá possuir:

- Frontmatter YAML.
- Objetivo.
- Quando utilizar.
- Entradas esperadas.
- Procedimento.
- Regras.
- Formato de saída.
- Exemplos.
- Restrições.

Não confundir Skills com módulos de software.

As Skills orientam o comportamento do agente. Os módulos implementam as operações reais.

Criar documentação:

docs/scene-ir/
├── architecture.md
├── data-model.md
├── schema-reference.md
├── timeline-system.md
├── animation-system.md
├── asset-registry.md
├── renderer-adapters.md
├── integration-guide.md
└── examples.md

---

# 13. TESTES OBRIGATÓRIOS

Implementar testes automatizados.

## Model tests
- Criação de cenas.
- Elementos válidos.
- Elementos inválidos.
- IDs duplicados.
- Campos obrigatórios.
- Tipos incompatíveis.

## Timeline tests
- Conversão de frames.
- Conversão de segundos.
- Overlap.
- Intervalos.
- Durações.
- Sincronização.

## Animation tests
- Keyframes.
- Interpolation.
- Easing.
- Sequências.
- Animações paralelas.
- Limites temporais.

## Asset tests
- Referências existentes.
- Arquivos inexistentes.
- Tipos incompatíveis.
- Resolução de caminhos.

## Compiler tests
- Normalização.
- Resolução de referências.
- Recursos não suportados.
- Compilação válida.

## Adapter tests
- Mapeamento de elementos.
- Mapeamento de animações.
- Compatibilidade.
- Geração de saída.

## Integration tests

Criar um teste completo que:

1. Receba um storyboard de exemplo.
2. Converta para Scene IR.
3. Valide o resultado.
4. Resolva os assets.
5. Compile a cena.
6. Execute o adaptador disponível.
7. Renderize um pequeno vídeo.
8. Verifique se o arquivo final foi produzido.
9. Verifique duração, resolução e FPS.

---

# 14. VISUAL QUALITY CONTROL

Preparar integração com um módulo de inspeção visual.

O sistema deverá permitir:

- Capturar frames em pontos específicos.
- Gerar thumbnails.
- Identificar elementos ausentes.
- Identificar problemas de composição.
- Identificar texto fora da área visível.
- Verificar erros de renderização.
- Comparar o resultado com a descrição da cena.

O QA visual deverá operar depois da renderização.

Quando identificar problemas, deverá informar qual cena e qual elemento precisam ser corrigidos.

Não gerar novamente o vídeo inteiro quando apenas uma cena puder ser corrigida e renderizada isoladamente.

---

# 15. REQUISITOS DE QUALIDADE

O código deverá respeitar:

- Separation of concerns.
- SOLID quando aplicável.
- Modular architecture.
- Strong typing.
- Structured logging.
- Deterministic behavior.
- Error handling.
- Automated tests.
- Versioned schemas.
- Backward compatibility.
- Reusable components.

Evitar:

- God classes.
- Dependências circulares.
- Lógica de renderização dentro dos modelos.
- Chamadas de LLM para tarefas determinísticas.
- Acoplamento ao Remotion.
- Duplicação de informações temporais.
- Hardcoded paths.
- Configurações espalhadas pelo projeto.

Não implementar recursos fictícios ou deixar interfaces vazias como se fossem integrações concluídas.

---

# 16. PLANO DE EXECUÇÃO

Executar a implementação em etapas.

## PHASE 1 — PROJECT AUDIT

Auditar o projeto e documentar a arquitetura existente.

Entregável:
- Relatório técnico.
- Mapa dos componentes existentes.
- Plano de integração.

## PHASE 2 — SCENE IR FOUNDATION

Implementar:
- Modelos.
- Schemas.
- Metadata.
- Canvas.
- Elements.
- Timeline.
- Transformations.
- Basic validation.

Entregável:
Uma cena válida pode ser construída, serializada, carregada e validada.

## PHASE 3 — ANIMATION AND COMPOSITION

Implementar:
- Keyframes.
- Easing.
- Animation sequences.
- Groups.
- Layers.
- Composition hierarchy.

Entregável:
Uma cena com múltiplos elementos e animações pode ser representada corretamente.

## PHASE 4 — ASSET AND AUDIO

Implementar:
- Asset Registry.
- Asset Resolver.
- Audio tracks.
- Markers.
- Synchronization contracts.

Entregável:
Uma cena pode referenciar imagens, vídeos e áudios de maneira centralizada.

## PHASE 5 — COMPILER AND ADAPTER

Implementar:
- Normalization.
- Scene Compiler.
- Capability Registry.
- Primeiro Render Adapter funcional.

Entregável:
O Scene IR pode ser transformado em uma cena renderizável.

## PHASE 6 — STORYBOARD INTEGRATION

Conectar o Storyboard Engine ao Scene IR.

Entregável:
Um storyboard produzido pelo agente pode ser convertido automaticamente em Scene IR.

## PHASE 7 — TESTING AND DOCUMENTATION

Executar testes completos, corrigir problemas e documentar a arquitetura.

Entregável:
Uma implementação funcional, documentada e integrada ao projeto existente.

---

# 17. CRITÉRIOS FINAIS DE ACEITAÇÃO

A implementação somente poderá ser considerada concluída quando:

1. O Scene IR possuir modelos formais.
2. Os schemas estiverem definidos e versionados.
3. O sistema representar cenas com múltiplos elementos.
4. A timeline funcionar com precisão em frames.
5. O sistema suportar animações baseadas em propriedades.
6. Os elementos puderem ser agrupados.
7. Os assets forem resolvidos pelo registro central.
8. Os dados forem validados antes da renderização.
9. O Scene Compiler funcionar.
10. Existir pelo menos um Render Adapter funcional.
11. O Storyboard Engine conseguir produzir Scene IR.
12. Um vídeo de teste puder ser renderizado de ponta a ponta.
13. Os testes automatizados estiverem passando.
14. A documentação explicar como adicionar novos elementos e renderizadores.

---

# 18. RELATÓRIO FINAL

Ao concluir, apresentar:

1. Resumo da arquitetura anterior.
2. Arquitetura implementada.
3. Arquivos criados.
4. Arquivos modificados.
5. Dependências adicionadas e justificativas.
6. Componentes efetivamente implementados.
7. Componentes ainda preparados, mas não implementados.
8. Testes executados e resultados.
9. Exemplo real de Scene IR produzido.
10. Exemplo de storyboard convertido.
11. Resultado da renderização de teste.
12. Limitações conhecidas.
13. Próximas melhorias recomendadas.

Não afirmar que uma integração está concluída sem demonstrar que ela foi executada.

## INSTRUÇÃO FINAL

Implemente o Scene IR como uma infraestrutura central do agente de produção audiovisual.

Priorize qualidade arquitetural, modularidade, interoperabilidade e integração com as funcionalidades existentes.

Não transforme a implementação em uma reescrita completa do projeto.

O resultado deve permitir que a inteligência criativa do agente evolua independentemente dos motores de renderização, mantendo uma representação técnica consistente e executável de cada cena audiovisual.