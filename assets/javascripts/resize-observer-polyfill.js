/* Local ResizeObserver stand-in.
 * Material's bundle would otherwise load a copy from a public CDN when
 * the browser has no native ResizeObserver. Current browsers already do.
 */
(function (root) {
  if (typeof root.ResizeObserver === "function") {
    return;
  }
  function ResizeObserverStub(callback) {
    this._callback = callback;
  }
  ResizeObserverStub.prototype.observe = function () {};
  ResizeObserverStub.prototype.unobserve = function () {};
  ResizeObserverStub.prototype.disconnect = function () {};
  root.ResizeObserver = ResizeObserverStub;
})(typeof window !== "undefined" ? window : this);
