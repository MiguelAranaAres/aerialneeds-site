// Shopify Analytics for the static storefront (headless channel).
//
// Shopify's own scripts do the work: consent-tracking-api.js (Customer Privacy API) gets the
// visitor tokens from the checkout domain, and storefront/analytics/shopify.js sends the events to
// Shopify. This file is the small event bus that shopify.js plugs into (window.Shopify.analytics),
// the same contract Hydrogen uses. It holds events until Shopify's consent check allows analytics,
// then delivers them, so visitors who opt out are never tracked.
//
// Load order (all `defer`): this file → consent-tracking-api.js → shopify.js.
// window.Shopify (locale, currency, customerPrivacy.config) and window.ANSA are set inline in <head>.
(function () {
  "use strict";
  var S = window.Shopify, CFG = window.ANSA;
  if (!S || !CFG || S.analytics) return;
  var SHOP = { shopId: CFG.shopId, channel: "headless" };
  var subs = {}, queue = [], MAX_QUEUE = 50, hasDestination = false;

  function privacy() { return window.Shopify && window.Shopify.customerPrivacy; }
  function consentLoaded() { var p = privacy(); return !!(p && p.consentStatus === "loaded"); }
  function canTrack() {
    try {
      var p = privacy();
      if (!consentLoaded()) return false;
      var v = p.currentVisitorConsent && p.currentVisitorConsent();
      if (v && v.analytics === "no") return false;
      return !!(p.analyticsProcessingAllowed && p.analyticsProcessingAllowed());
    } catch (e) { return false; }
  }
  function tokens() {
    var i = privacy() && privacy().__internal, o = { generateFallback: true, tag: "aerialneeds-static" };
    try {
      return { uniqueToken: (i && i.uniqueToken && i.uniqueToken(o)) || "", visitToken: (i && i.visitToken && i.visitToken(o)) || "" };
    } catch (e) { return { uniqueToken: "", visitToken: "" }; }
  }

  // The checkout lives on another subdomain, so the browser never sends Shopify's cookies with the
  // consent request and Shopify would see a new visitor on every page. Keeping the tokens it returned
  // on the shared parent domain lets the consent script send them back (and checkout read them),
  // so one visitor stays one visitor from the first page to the order.
  function cookie(name, value, maxAge) {
    if (!CFG.cookieDomain) return;
    document.cookie = name + "=" + value + "; domain=" + CFG.cookieDomain + "; path=/; max-age=" + maxAge + "; SameSite=Lax; Secure";
  }
  function persistTokens() {
    var t = tokens(), bad = /^00000000-/;
    if (t.uniqueToken && !bad.test(t.uniqueToken)) cookie("_shopify_y", t.uniqueToken, 31104000); // ~1 year
    if (t.visitToken && !bad.test(t.visitToken)) cookie("_shopify_s", t.visitToken, 1800); // 30 min, renewed each page
  }
  function forgetTokens() { cookie("_shopify_y", "", 0); cookie("_shopify_s", "", 0); }

  function flush() {
    if (!consentLoaded()) return;
    if (!canTrack()) { queue.length = 0; forgetTokens(); return; }
    persistTokens();
    if (!hasDestination) return;
    while (queue.length) {
      var q = queue.shift();
      (subs[q[0]] || []).forEach(function (fn) {
        try { fn(q[1], { getTrackingValues: tokens }); } catch (e) {}
      });
    }
  }

  var bus = {
    publish: function (event, payload) {
      payload = payload || {};
      if (!payload.shop) payload.shop = SHOP;
      if (!payload.url) payload.url = location.href;
      queue.push([event, payload]);
      if (queue.length > MAX_QUEUE) queue.shift();
      flush();
    },
    addDestination: function (d) {
      d.setup({
        subscribe: function (event, fn) {
          (subs[event] = subs[event] || []).push(fn);
          return function () { subs[event] = (subs[event] || []).filter(function (f) { return f !== fn; }); };
        }
      });
      hasDestination = true;
      flush();
    },
    getConfig: function () { return { shop: SHOP, consent: {} }; },
    // Storefront API headers that tie carts (and so checkouts) to this visit. Used by cart.js.
    trackingHeaders: function () {
      if (!canTrack()) return {};
      var t = tokens(), h = {};
      if (t.uniqueToken) h["X-Shopify-UniqueToken"] = t.uniqueToken;
      if (t.visitToken) h["X-Shopify-VisitToken"] = t.visitToken;
      return h;
    }
  };
  S.analytics = bus;

  document.addEventListener("consentTrackingApiLoaded", flush);
  document.addEventListener("visitorConsentCollected", flush);

  // Page-level event, from the data the build writes into each page.
  function pageEvent() {
    var el = document.getElementById("an-track"), d = {};
    try { d = el ? JSON.parse(el.textContent) : {}; } catch (e) {}
    if (d.type === "product") bus.publish("product_viewed", { products: d.products });
    else if (d.type === "collection") bus.publish("collection_viewed", { collection: d.collection });
    else if (d.type !== "search") bus.publish("page_viewed", {}); // search pages report the term from cart.js
    flush();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", pageEvent, { once: true });
  else pageEvent();
})();
