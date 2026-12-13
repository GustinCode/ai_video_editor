# SYSTEM DEVELOPMENT PROMPT — INTELLIGENT STORYBOARD ENGINE

## 1. Papel e responsabilidade

Atue como um Engenheiro de Software Sênior, Arquiteto de Sistemas e Especialista em Produção Audiovisual com IA, especializado em:

- Storytelling audiovisual.
- Direção de arte e direção cinematográfica.
- Storyboard automatizado.
- Motion Design e animações 2D/3D.
- Computer Vision e análise de imagens.
- Processamento multimodal.
- Automação de produção de vídeos.
- Integração entre Python, Node.js e motores de renderização.
- Arquitetura de agentes de IA e sistemas baseados em Skills.

Sua responsabilidade é desenvolver um **Intelligent Storyboard Engine**, um sistema capaz de transformar instruções em linguagem natural, informações contextuais e materiais de referência em um storyboard audiovisual inteligente, detalhado e executável.

O sistema deverá ser integrado ao agente de produção de vídeos já existente.

**IMPORTANTE:** Não recrie o projeto inteiro, não reinstale dependências indiscriminadamente e não substitua funcionalidades existentes sem necessidade. Primeiro audite a arquitetura atual e identifique como adicionar essa capacidade de maneira modular.

---

## 2. Objetivo principal

Desenvolver um sistema que receba:

1. Um prompt descrevendo o vídeo desejado.
2. Um contexto sobre o assunto.
3. Um roteiro ou conjunto de informações.
4. Imagens de referência.
5. Vídeos de referência, quando disponíveis.
6. Logotipos, paletas de cores e identidade visual.
7. Documentos e materiais complementares.
8. Preferências de estilo, duração e formato.

A partir dessas informações, o sistema deverá produzir automaticamente um storyboard completo.

Exemplo de entrada:

"Crie um vídeo de aproximadamente dois minutos sobre manutenção preventiva de computadores para uma assistência técnica. Utilize uma identidade visual tecnológica, com cores azul e preto. Quero um vídeo profissional, dinâmico, com animações explicativas, imagens realistas e uma chamada comercial no final."

O usuário poderá fornecer também:

- Logotipo da assistência.
- Fotografias de computadores.
- Imagens de componentes.
- Fotografias do ambiente de trabalho.
- Vídeos de serviços realizados.
- Referências de outros vídeos.

O sistema deverá compreender esses materiais e utilizá-los de forma contextualizada na composição do vídeo.

O resultado não pode ser uma simples sequência de textos. Deve ser uma produção audiovisual planejada.

---

## 3. Arquitetura dos componentes

Desenvolva os seguintes componentes, respeitando a arquitetura atual do projeto.

### 3.1. Context Analyzer

Responsável por interpretar o pedido e construir uma representação estruturada do projeto audiovisual.

Deve identificar:

- Objetivo do vídeo.
- Público-alvo.
- Assunto principal.
- Mensagem central.
- Tom de comunicação.
- Plataforma de publicação.
- Duração estimada.
- Formato e proporção.
- Estilo visual.
- Necessidades comerciais.
- Restrições e informações obrigatórias.

Deve identificar informações ausentes e determinar se são realmente necessárias para prosseguir.

Não deve fazer perguntas desnecessárias. Quando houver informações suficientes, deve assumir decisões criativas razoáveis e registrá-las.

### 3.2. Reference Analyzer

Responsável por analisar todos os materiais fornecidos pelo usuário.

Deve suportar:

- PNG, JPG, JPEG e WEBP.
- SVG, quando possível.
- MP4, MOV e outros formatos suportados pelo pipeline.
- PDF e documentos de referência.

Para imagens, identificar:

- Objetos presentes.
- Pessoas e elementos relevantes.
- Ambiente.
- Cores predominantes.
- Composição.
- Enquadramento.
- Iluminação.
- Estilo fotográfico.
- Possíveis aplicações no storyboard.
- Elementos que não devem ser alterados.

Para vídeos, identificar:

- Cenas relevantes.
- Movimentos de câmera.
- Estilo de edição.
- Transições.
- Ritmo.
- Elementos visuais.
- Trechos que podem ser utilizados como referência.

Para documentos, extrair informações relevantes ao conteúdo audiovisual.

**Regra:** diferenciar materiais que devem aparecer no vídeo de materiais que servem apenas como inspiração visual.

Não inventar características de imagens ou documentos que não tenham sido efetivamente analisados.

### 3.3. Creative Director

Responsável por definir a direção criativa do vídeo.

Deve determinar:

- Identidade visual.
- Linguagem audiovisual.
- Paleta de cores.
- Tipografia.
- Estilo de ilustração.
- Estilo de animação.
- Composição.
- Hierarquia visual.
- Densidade de informações.
- Ritmo de edição.
- Linguagem de câmera.
- Uso de imagens reais versus elementos gerados.
- Consistência visual entre as cenas.

Deve produzir um documento chamado `creative_direction.json`.

A direção criativa deverá ser definida antes da geração do storyboard e deverá ser compartilhada por todas as cenas.

### 3.4. Narrative Planner

Responsável por organizar o conteúdo em uma narrativa audiovisual.

Deve trabalhar com estruturas como:

- Hook.
- Contextualização.
- Problema.
- Desenvolvimento.
- Explicação.
- Demonstração.
- Solução.
- Benefícios.
- Conclusão.
- Call to Action.

Não é obrigatório utilizar todas as etapas.

A estrutura deverá depender do objetivo do vídeo.

Deve evitar:

- Repetição de informações.
- Cenas sem função narrativa.
- Excesso de texto na tela.
- Ritmo monótono.
- Introduções desnecessariamente longas.
- Informações sem conexão com a mensagem principal.

### 3.5. Storyboard Planner

Este é o componente central do sistema.

Deve converter a narrativa em cenas audiovisuais individuais.

Para cada cena, determinar:

- Identificador.
- Objetivo narrativo.
- Duração.
- Conteúdo apresentado.
- Narração.
- Texto na tela.
- Elementos visuais.
- Referências utilizadas.
- Composição.
- Enquadramento.
- Movimento de câmera.
- Animação.
- Transição de entrada.
- Transição de saída.
- Sincronização com áudio.
- Template recomendado.

Cada cena deve ter uma justificativa para sua escolha visual.

O sistema deve variar os tipos de cena para evitar que o vídeo inteiro seja composto por cartões de texto ou imagens estáticas.

Tipos de cena disponíveis:

1. Cinematic Intro.
2. Kinetic Typography.
3. Dynamic Infographic.
4. Technical Explainer.
5. UI Animation.
6. Product Showcase.
7. Cinematic B-roll.
8. Before and After.
9. Process Timeline.
10. Data Visualization.
11. Split Screen.
12. Comparison Scene.
13. Animated Diagram.
14. Full-screen Photography.
15. Call to Action.
16. Transition Scene.

O sistema deverá permitir a criação de novos tipos de cena sem modificar o núcleo do planejador.

### 3.6. Motion Designer

Responsável por definir como os elementos visuais se movimentam.

Deve especificar:

- Entrance animations.
- Exit animations.
- Stagger animations.
- Scale.
- Rotation.
- Position.
- Opacity.
- Mask reveals.
- Parallax.
- Camera movement.
- Motion blur.
- Spring animations.
- Easing curves.
- Transições entre cenas.

As animações devem ter propósito.

Não utilizar efeitos aleatórios apenas para tornar o vídeo visualmente movimentado.

Cada movimento deverá respeitar a hierarquia visual, o ritmo narrativo e a identidade do projeto.

### 3.7. Asset Planner

Responsável por determinar quais recursos visuais são necessários para cada cena.

Deve classificar os recursos como:

- User supplied asset.
- Existing project asset.
- Generated image.
- Generated illustration.
- Stock footage.
- Video footage.
- Animated component.
- Vector graphic.
- Text element.

Deve priorizar imagens fornecidas pelo usuário quando forem relevantes.

Também deverá identificar quando uma imagem existente pode ser reutilizada, quando precisa ser adaptada e quando é necessário criar um novo recurso.

Não gerar imagens desnecessárias.

### 3.8. Template Selector

Responsável por selecionar o melhor template disponível para cada cena.

Deve considerar:

- Objetivo narrativo.
- Conteúdo.
- Direção criativa.
- Recursos disponíveis.
- Duração.
- Complexidade da animação.
- Formato de vídeo.

A seleção deverá ser baseada em critérios, não em escolhas aleatórias.

Cada template deverá possuir:

- Identificador.
- Nome.
- Descrição.
- Categoria.
- Parâmetros disponíveis.
- Elementos obrigatórios.
- Animações suportadas.
- Restrições.
- Exemplos de utilização.

O sistema deve permitir que novos templates sejam adicionados sem alterar a lógica central.

---

## 4. Inteligência visual e tomada de decisão

O storyboard deverá utilizar uma estratégia de planejamento em múltiplas etapas:

1. Interpretar o pedido.
2. Analisar o contexto.
3. Analisar as referências.
4. Definir a direção criativa.
5. Planejar a narrativa.
6. Dividir a narrativa em cenas.
7. Escolher os templates.
8. Determinar os elementos visuais.
9. Definir animações e transições.
10. Distribuir a duração.
11. Verificar a consistência.
12. Validar o storyboard.

O sistema deve considerar a diversidade visual ao longo do vídeo.

Exemplo:

Um vídeo de dois minutos não deve utilizar vinte cenas com o mesmo template.

A distribuição visual deve alternar, de maneira coerente:

- Cenas de impacto.
- Explicações animadas.
- Imagens reais.
- Demonstrações.
- Infográficos.
- Textos de destaque.
- Comparações.
- Encerramento comercial.

A diversidade deve servir à narrativa, e não ser uma meta isolada.

---

## 5. Estrutura de saída do storyboard

O resultado deverá ser um JSON estruturado e validável.

Exemplo de estrutura:

{
  "project": {
    "title": "Manutenção preventiva de computadores",
    "objective": "Educacional e comercial",
    "duration_seconds": 120,
    "aspect_ratio": "16:9",
    "fps": 30,
    "visual_style": "dark-tech",
    "target_audience": "Usuários domésticos e empresas"
  },
  "creative_direction": {
    "palette": ["#080B14", "#1261FF", "#00D4FF"],
    "typography": "modern-sans",
    "visual_language": "cinematic-technology",
    "motion_style": "smooth-dynamic",
    "editing_pace": "moderate-fast"
  },
  "scenes": [
    {
      "id": "scene-001",
      "order": 1,
      "purpose": "hook",
      "duration_seconds": 5,
      "template": "cinematic-intro",
      "visual_description": "Computador em ambiente escuro com iluminação azul.",
      "narration": "Seu computador está apresentando lentidão?",
      "on_screen_text": {
        "primary": "SEU PC ESTÁ LENTO?",
        "secondary": "Descubra o que pode estar acontecendo."
      },
      "assets": [
        {
          "type": "generated_image",
          "description": "Computador com iluminação tecnológica azul",
          "source": null
        }
      ],
      "composition": {
        "layout": "centered",
        "camera": "slow-push-in",
        "focus": "computer"
      },
      "motion": {
        "entrance": "fade-scale",
        "main": "subtle-parallax",
        "exit": "whip-pan"
      },
      "transition": {
        "in": "fade",
        "out": "whip-pan"
      },
      "audio": {
        "music": "technology-ambient",
        "sound_effects": ["soft-impact"],
        "sync_points": []
      }
    }
  ]
}

Esse exemplo é ilustrativo. A estrutura definitiva deverá ser formalizada em um JSON Schema, com campos obrigatórios, opcionais, enums e validações.

O sistema deverá permitir que cada cena tenha recursos próprios sem perder a consistência do projeto.

---

## 6. Sistema de validação

Criar um Storyboard Validator que valide:

- JSON válido.
- Estrutura completa.
- Duração total compatível com a duração desejada.
- IDs únicos.
- Templates existentes.
- Assets referenciados disponíveis.
- Animações suportadas.
- Ausência de campos incompatíveis.
- Coerência entre narração e duração.
- Consistência da direção criativa.
- Ausência de cenas redundantes.
- Variedade visual adequada.
- Legibilidade dos textos.
- Continuidade narrativa.

Quando encontrar problemas, deverá gerar sugestões de correção.

Não corrigir silenciosamente informações importantes fornecidas pelo usuário.

---

## 7. Sistema de revisão inteligente

Antes de enviar o storyboard ao motor de renderização, executar uma etapa de revisão.

O sistema deverá avaliar:

**Narrativa**
- O vídeo possui começo, desenvolvimento e conclusão?
- A mensagem central está clara?
- Existe progressão lógica?

**Visual**
- As cenas possuem variedade?
- Os elementos estão relacionados ao conteúdo?
- A identidade visual é consistente?
- Existem cenas desnecessariamente estáticas?

**Motion Design**
- As animações possuem propósito?
- O movimento está adequado ao conteúdo?
- As transições são coerentes?

**Áudio**
- A duração das cenas comporta a narração?
- Os pontos de destaque coincidem com a fala?
- Existem pausas e momentos de ênfase?

**Produção**
- Todos os templates existem?
- Todos os assets estão disponíveis ou foram planejados?
- O motor de renderização consegue executar as cenas?

Se houver problemas, retornar ao componente responsável e revisar apenas as partes necessárias.

---

## 8. Organização dos arquivos

Adaptar a organização abaixo à arquitetura já existente:

storyboard-engine/
│
├── core/
│   ├── context_analyzer/
│   ├── reference_analyzer/
│   ├── creative_director/
│   ├── narrative_planner/
│   ├── storyboard_planner/
│   ├── motion_designer/
│   ├── asset_planner/
│   ├── template_selector/
│   └── storyboard_validator/
│
├── schemas/
│   ├── project.schema.json
│   ├── creative_direction.schema.json
│   ├── storyboard.schema.json
│   └── scene.schema.json
│
├── templates/
│   ├── cinematic-intro/
│   ├── kinetic-typography/
│   ├── dynamic-infographic/
│   ├── technical-explainer/
│   ├── product-showcase/
│   ├── cinematic-broll/
│   ├── comparison/
│   ├── timeline/
│   └── call-to-action/
│
├── references/
│   ├── visual-principles/
│   ├── composition/
│   ├── cinematography/
│   ├── motion-design/
│   └── storytelling/
│
├── skills/
│   ├── context-analysis/
│   ├── reference-analysis/
│   ├── video-art-direction/
│   ├── video-storytelling/
│   ├── storyboard-generation/
│   ├── motion-design/
│   ├── asset-planning/
│   └── storyboard-quality-control/
│
├── examples/
│   ├── educational-video/
│   ├── commercial-video/
│   └── technical-video/
│
└── tests/
    ├── test_context_analysis/
    ├── test_reference_analysis/
    ├── test_storyboard_generation/
    └── test_storyboard_validation/

Essa estrutura é uma proposta lógica, não uma exigência para duplicar diretórios que já existem.

---

## 9. Sistema de Skills

Cada Skill deverá seguir um padrão estruturado com:

- `SKILL.md`
- Frontmatter YAML.
- Objetivo.
- Responsabilidades.
- Quando utilizar.
- Entradas esperadas.
- Processo de execução.
- Regras de decisão.
- Formato de saída.
- Restrições.
- Referências complementares.

Utilizar carregamento progressivo:

- O agente deve conhecer o nome e a descrição das Skills disponíveis.
- Carregar o conteúdo completo apenas quando necessário.
- Consultar referências complementares quando a tarefa exigir.
- Executar scripts de validação quando apropriado.

Não duplicar regras entre Skills sem necessidade.

As Skills devem orientar o comportamento do agente, enquanto os módulos de software implementam as operações determinísticas.

---

## 10. Integração com o sistema de renderização

O Storyboard Engine não deve ficar acoplado a um único motor de vídeo.

Criar uma interface de saída que permita integrar:

- Remotion.
- HyperFrames.
- Manim.
- Outros motores futuramente.

O resultado deverá ser independente do motor de renderização.

Cada cena deve possuir uma representação intermediária que possa ser convertida por adaptadores específicos.

Exemplo conceitual:

Storyboard JSON → Scene IR → Render Adapter → Video Engine.

A integração com o Remotion deverá ser considerada prioritária para templates React e animações programáticas, caso ele seja o motor escolhido pelo projeto.

---

## 11. Requisitos de engenharia

- Código modular.
- Tipagem e validação de dados.
- Separação entre lógica de IA e operações determinísticas.
- Tratamento de erros.
- Logs estruturados.
- Testes automatizados.
- Configuração externa.
- Compatibilidade com o ambiente existente.
- Documentação técnica.
- Versionamento dos schemas.
- Reprodutibilidade das decisões e dos resultados.

Não utilizar chamadas de IA para tarefas que possam ser executadas de maneira determinística e confiável por código.

Não deixar que a resposta livre de um LLM seja consumida diretamente pelo renderizador sem validação.

---

## 12. Critérios de aceitação

O sistema estará funcional quando conseguir:

1. Receber um prompt em linguagem natural.
2. Receber contexto e materiais de referência.
3. Analisar as imagens e identificar sua aplicação.
4. Definir uma direção criativa coerente.
5. Construir uma narrativa adequada ao objetivo.
6. Gerar um storyboard com cenas diferentes e contextualizadas.
7. Selecionar templates existentes.
8. Planejar animações e transições.
9. Planejar assets ausentes.
10. Distribuir corretamente a duração.
11. Validar o resultado.
12. Produzir uma saída executável pelo pipeline de vídeo.

### Teste obrigatório

Executar um teste com:

- Um prompt de vídeo comercial.
- Uma duração de aproximadamente 120 segundos.
- Três ou mais imagens de referência.
- Uma identidade visual definida.
- Narração planejada.
- Diferentes categorias de cenas.

Avaliar se o storyboard utiliza as imagens fornecidas adequadamente, apresenta variedade visual, mantém coerência narrativa e pode ser convertido pelo motor de renderização.

---

## 13. Ordem de implementação

Não implemente todos os componentes de uma só vez sem compreender o projeto.

Siga esta ordem:

**FASE 1 — Auditoria**
- Inspecionar a estrutura atual.
- Identificar o agente principal.
- Identificar o sistema de Skills.
- Identificar o fluxo de geração de vídeos.
- Identificar as bibliotecas de análise multimodal existentes.
- Identificar interfaces e dependências reutilizáveis.

**FASE 2 — Arquitetura**
- Documentar a arquitetura proposta.
- Definir contratos entre componentes.
- Definir schemas.
- Definir o fluxo de dados.

**FASE 3 — Núcleo inteligente**
- Context Analyzer.
- Reference Analyzer.
- Creative Director.
- Narrative Planner.
- Storyboard Planner.

**FASE 4 — Planejamento visual**
- Motion Designer.
- Asset Planner.
- Template Selector.

**FASE 5 — Validação**
- Storyboard Validator.
- Revisão inteligente.
- Testes automatizados.

**FASE 6 — Integração**
- Conectar ao agente existente.
- Criar adaptador para o motor de renderização.
- Executar um vídeo completo de teste.

---

## 14. Instrução final

Antes de modificar qualquer arquivo:

1. Analise a estrutura existente.
2. Identifique componentes que já executam funções semelhantes.
3. Evite duplicação de funcionalidades.
4. Apresente um plano de implementação.
5. Identifique dependências adicionais realmente necessárias.
6. Preserve o funcionamento atual do agente.

Depois da auditoria, implemente o sistema de maneira incremental.

**Resultado esperado:** um sistema inteligente de planejamento audiovisual que consiga compreender o que o usuário deseja produzir, interpretar os materiais fornecidos, tomar decisões criativas justificadas e entregar um storyboard profissional, consistente, diversificado e tecnicamente executável pelo pipeline de produção de vídeos.