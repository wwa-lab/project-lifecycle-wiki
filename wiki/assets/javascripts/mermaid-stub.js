/* Local mermaid stand-in so the theme never loads a public CDN copy.
 * This site does not ship mermaid diagrams; the stub is a no-op.
 */
(function (root) {
  if (root.mermaid && typeof root.mermaid !== "undefined" && !(root.mermaid instanceof Element)) {
    return;
  }
  root.mermaid = {
    initialize: function () {},
    run: function () {},
    init: function () {},
    contentLoaded: function () {},
  };
})(typeof window !== "undefined" ? window : this);
