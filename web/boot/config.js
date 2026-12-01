/* ============================================================================
 * Hermes 启动动画 · 生产配置
 * ----------------------------------------------------------------------------
 * 改这里就够了，不用动 splash.js。改完重启应用生效。
 * ========================================================================== */

/* 配音：en = 英文（boot/audio/en/*.mp3）；zh = 中文（本包未附带中文音频） */
window.__HB_VOICE_LANG__ = 'en';

/* 配音文件根目录（相对 index.html） */
window.__HB_AUDIO_BASE__ = 'boot/audio/';

window.__DSH_STARTUP__ = {
  enabled: true,               /* 总开关：false 就完全不播 */
  mode: 'always',              /* always = 每次启动都播 */
  theme: 'light',              /* light = 暖白档案底板 / dark = 暗底 */
  speed: 1,                    /* 整段快慢，0.35 - 3 */
  requireInteraction: true,    /* 第 1、2 幕停下来等 Enter / 点击（有互动才有声音） */
  allowSkip: true,             /* 右上角 SKIP + Esc 可跳过 */
  sound: true,
  voiceSource: 'asset',        /* asset = 用 mp3 / tts = 用系统语音合成 */
  voiceLang: 'en',

  /* 标识：text = 只用 H E R M E S 字标（人像已从第三幕/终幕撤掉） */
  logo: 'text',

  /* 身份卡 */
  identity: 'Mirlord',
  identityId: '0009',
  accessLevel: '3',

  /* 文案 */
  brand1: 'LINK BUDGET',
  brand2: 'SATELLITE-TO-GROUND',
  brand3a: 'LINK',
  brand3b: 'BUDGET',
  orgZh: '',           /* 黑幕中文行：留空则不显示 */
  orgEn: 'LINK BUDGET',
  orgSub: 'SATELLITE-TO-GROUND · LINK BUDGET',
  welcomeBox: 'LINK BUDGET',
  footer: 'POWERED BY NOUS RESEARCH',

  /* 配色 */
  accent: '#ff7500',
  glitchA: '#ff3b30',
  glitchB: '#2971b8'
};
