// AUTO-GENERATED FROM schemas/storyboard.schema.json & schemas/scene-ir.schema.json
// DO NOT EDIT BY HAND — run `python -m video_pipeline.schema_sync` to regenerate.

export const STORYBOARD_SCHEMA_VERSION = '1.0.0' as const;
export const SCENE_IR_SCHEMA_VERSION = '1.0.0' as const;

export type ScriptTemplateId = 'educational' | 'listicle' | 'myth_busting' | 'product_promo' | 'before_after' | 'commercial_showcase' | 'diagnostic_reasons';
export type TargetPlatformId = 'instagram_reels' | 'facebook_reels' | 'instagram_feed' | 'facebook_feed' | 'facebook_watch' | 'cross_platform_meta';
export type AspectRatioId = '9:16' | '4:5' | '1:1' | '16:9';
export type ThemeRefId = 'technology' | 'educational' | 'documentary' | 'business' | 'science' | 'gr_informatica';
export type VisualTemplateId = 'hero_kinetic' | 'kinetic_typography' | 'split_cards' | 'manim_diagram' | 'metrics_grid' | 'ui_animation' | 'comparison_split' | 'process_timeline' | 'checklist_steps' | 'media_showcase' | 'payoff_cta';
export type TransitionKind = 'dip_cut' | 'morph' | 'blur_swap' | 'colour_flood';
export type EntranceEaseId = 'expo.out' | 'power4.out' | 'cubic.in_out' | 'linear';
export type SceneIRElementType = 'text' | 'shape' | 'image' | 'video' | 'manim_video' | 'group';
export type SceneIRAssetMediaType = 'image' | 'video' | 'audio' | 'manim_video';
export type SceneSyncActionId = 'step_focus' | 'word_emphasis' | 'reveal_after' | 'counter_peak';
