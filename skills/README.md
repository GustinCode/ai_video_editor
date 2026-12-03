# Skills & Diretrizes de Direção, Movimento e QA

Este diretório reúne as skills oficiais integradas ao pipeline automatizado de vídeo:

1. **Impeccable (`./impeccable`)**: Vocabulário de direção de arte, hierarquia tipográfica, copy enxuto, escolha de paleta intencional e bloqueio de clichês visuais ("AI slop"). Usada na **Etapa 1** para estruturar roteiro, cenas, ganchos virais e tokens visuais.
2. **HyperFrames (`./hyperframes`)**: Regras determinísticas de movimento quadro a quadro — *frame 0* já preenchido com gancho visual, curvas de *easing* por função (`expo.out` na entrada, `power3.in` na saída), revelação por palavra com leve desfoque inicial e cortes motivados no pico de velocidade. Usada na **Etapa 4**.
3. **Remotion Official Skills (`./remotion-skills`)**: Boas práticas para composições programáticas em React (`useCurrentFrame`, `interpolate`, `@remotion/captions`, `@remotion/transitions`, tipografia e sincronia por palavra). Usada na **Etapa 4**.
4. **Taste Skill (`./taste-skill`)**: Camada final de QA estético e técnico (*finish gate*) — valida contraste WCAG, respeito estrito às *Safe Zones* de cada rede social, ausência de quadros pretos no *frame 0* e conformidade de áudio/vídeo antes da exportação final na **Etapa 5**.
