import React from 'react';
import {
  BeforeAfterTemplate,
  ChecklistStepsTemplate,
  DynamicInfographicTemplate,
  HeroKineticTemplate,
  KineticTypographyTemplate,
  ManimExplainerTemplate,
  MediaShowcaseTemplate,
  PayoffCtaTemplate,
  ProcessTimelineTemplate,
  SplitCardsTemplate,
  UiAnimationTemplate,
  type SceneTemplateProps,
} from './SceneTemplates';

export const TemplateRouter: React.FC<SceneTemplateProps> = (props) => {
  switch (props.beat.visual_type) {
    case 'hero_kinetic':
      return <HeroKineticTemplate {...props} />;
    case 'kinetic_typography':
      return <KineticTypographyTemplate {...props} />;
    case 'manim_diagram':
      return <ManimExplainerTemplate {...props} />;
    case 'media_showcase':
      return <MediaShowcaseTemplate {...props} />;
    case 'comparison_split':
      return <BeforeAfterTemplate {...props} />;
    case 'ui_animation':
      return <UiAnimationTemplate {...props} />;
    case 'metrics_grid':
      return <DynamicInfographicTemplate {...props} />;
    case 'process_timeline':
      return <ProcessTimelineTemplate {...props} />;
    case 'checklist_steps':
      return <ChecklistStepsTemplate {...props} />;
    case 'payoff_cta':
      return <PayoffCtaTemplate {...props} />;
    case 'split_cards':
    default:
      return <SplitCardsTemplate {...props} />;
  }
};
