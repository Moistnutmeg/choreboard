// The admin page's theme menu. Loaded in the head, so the saved theme is there before the first paint.
import { themeMenu } from '../../moist-kit/kit/kit.js';

addEventListener('DOMContentLoaded', () => themeMenu(document.getElementById('theme')));
