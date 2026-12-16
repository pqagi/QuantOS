// ==UserScript==
// @name         AndroidMonkey — QuantOS master loader
// @namespace    quantos.one
// @version      0.0.1
// @description  One wrapper user script for QuantOS. Loads only the
//              modules a pipeline place needs, from the mirrored
//              GitHub source, and renders from local cache.
// @match        *://*/*
// @grant        GM_getValue
// @grant        GM_setValue
// ==/UserScript==
//
// Skeleton. The one init button is 🕹️ — non-negotiable default glyph;
// an empty setting falls back to it. No extra settings visible.
// GM memory at user script level carries personal-vs-global switching.
// Main-page and iframe communication uses the QuantOS standard
// (clipboard parcels as the return channel, z-index as the token),
// never postMessage at this stage.

(function () {
  'use strict';
  // TODO: resolver → precache → render from cache only.
})();
