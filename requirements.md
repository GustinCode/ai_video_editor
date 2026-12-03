Atue como um Engenheiro de Software Sênior especializado em automação de mídia, pipelines de vídeo e agentes de IA. 

Estou iniciando um projeto de edição e geração automatizada de vídeos com IA. Preciso que você prepare a estrutura inicial do repositório, configure o ambiente e instale as dependências, skills e ferramentas abaixo, organizando-as em um pipeline coeso:

### Repositórios e Fontes (GitHub):
Utilize os repositórios oficiais abaixo como base para clonagem, leitura de documentação (`README.md` / `SKILL.md`) e instalação:

**Core (Movimento, Direção e Acabamento):**
- **HyperFrames:** `https://github.com/heygen-com/hyperframes`
- **Impeccable:** `https://github.com/pbakaus/impeccable`
- **Taste Skill:** `https://github.com/leonxlnx/taste-skill`
- **Remotion:** `https://github.com/remotion-dev/remotion` (ou inicializar via `npx create-video@latest`)
- **Remotion Official Skills:** `https://github.com/remotion-dev/skills`

**Módulos Educacionais, Áudio e Edição:**
- **Manim Community:** `https://github.com/ManimCommunity/manim`
- **Auto-Editor:** `https://github.com/WyattBlue/auto-editor`
- **WhisperX:** `https://github.com/m-bain/whisperX` (e/ou `https://github.com/SYSTRAN/faster-whisper`)
- **TTS Local (Narração):** `https://github.com/hexgrad/kokoro` ou `https://github.com/rhasspy/piper`)

### Stack e Arquitetura do Pipeline:
1. **HyperFrames:** Configurar para geração de movimentos e animações visuais fluidas, evitando layouts estáticos ou genéricos gerados apenas por código puro.
2. **Impeccable:** Configurar como skill/módulo de regras de direção de arte (definindo diretrizes de cortes, ritmo, direção, enquadramento, copy, layout e design). Deve trabalhar em conjunto com o HyperFrames.
3. **Taste Skill:** Configurar como camada de revisão e acabamento final (pós-processamento/QA visual) para identificar falhas estéticas, corrigir inconsistências e garantir um padrão profissional.
4. **Remotion + Remotion Skills:** Instalar e estruturar o projeto base para renderização programática de gráficos, tipografia dinâmica e layouts elaborados em React, usando as skills oficiais para garantir componentes prontos e boas práticas.
5. **Manim Community:** Configurar em ambiente Python isolado para renderizar animações técnicas, diagramas, algoritmos e explicações conceituais que serão compostas dentro do Remotion.
6. **Auto-Editor + WhisperX + FFmpeg (v8.0 ou mais recente disponível no sistema):** Configurar o pipeline de áudio e edição de bruto para corte automático de silêncios/respirações longas, transcrição com timestamps exatos por palavra (sincronia fina de legendas e gatilhos visuais) e remoção de falas repetidas.
7. **TTS Local (Kokoro ou Piper):** Configurar opcionalmente no pipeline de áudio para geração de narrações (*voiceover*) locais com baixa latência.

### Suas Tarefas Iniciais:
1. **Verificação de Ambiente:** Verifique quais dependências já estão instaladas no meu sistema (Node.js, Python, FFmpeg, Git, dependências de sistema para Manim/Cairo, pacotes globais) e aponte o que precisa ser instalado ou atualizado.
2. **Arquitetura de Pastas:** Crie uma estrutura de diretórios limpa e modular separando:
   - `/audio-pipeline` (Auto-Editor, WhisperX, FFmpeg e TTS)
   - `/video-engine` (Remotion e HyperFrames)
   - `/manim-scenes` (Cenas e animações educacionais em Python)
   - `/skills` (Regras e instruções do Impeccable, Taste Skill e Remotion Skills)
3. **Clonagem e Instalação Guiada:** Leia as instruções de instalação dos repositórios listados acima e execute a configuração de cada módulo em ambientes isolados (ex: `venv`/`uv` para Python e `npm`/`pnpm` para Node) para evitar conflitos de dependências.

Comece analisando o diretório atual e me apresentando o plano de execução junto com a verificação do ambiente.
