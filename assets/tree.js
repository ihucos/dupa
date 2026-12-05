$(function () {
  var $modal = $('#modal');
  var $content = $modal.find('.content');

  function closeModal() {
    $modal.removeClass('open');
    $content.empty();
    $('body').css('overflow', '');
  }
  $modal.find('.close').on('click', closeModal);
  $modal.on('click', function (e) { if (e.target === this) closeModal(); });
  $(document).on('keydown', function (e) { if (e.key === 'Escape') closeModal(); });

  function openArticle(href) {
    $modal.addClass('open');
    $('body').css('overflow', 'hidden');
    $content.html('<p class="loading">loading\u2026</p>');
    var sep = href.indexOf('?') === -1 ? '?' : '&';
    // Stream the article fragment and render it progressively.
    fetch(href + sep + 'fragment=1')
      .then(function (r) {
        if (!r.body || !r.body.getReader) {
          return r.text().then(function (t) { $content.html(t); });
        }
        var reader = r.body.getReader();
        var dec = new TextDecoder();
        var started = false;
        function pump() {
          return reader.read().then(function (res) {
            if (res.done) return;
            if (!started) { $content.empty(); started = true; }
            $content.append(dec.decode(res.value, {stream: true}));
            return pump();
          });
        }
        return pump();
      })
      .catch(function () { $content.html('<p>could not load article</p>'); });
  }

  $('#tree').jstree({
    core: {
      data: function (node, cb) {
        // ids are URL-encoded (folder names contain spaces); jQuery re-encodes
        // query params, so decode first.
        var path = node.id === '#' ? '' : decodeURIComponent(node.id);
        $.getJSON('/api/tree', {path: path}, function (data) { cb(data); });
      },
      check_callback: true,
      // Re-clicking the same name must reopen its article in the modal.
      allow_reselect: true
    },
    // No icons: the theme's folder/file icons are stripped in tree.css, and
    // only the disclosure arrow remains.
    plugins: ['wholerow']
  });

  // The disclosure arrow on the left expands / collapses a node (jsTree's own
  // .jstree-ocl handler), growing its children the first time. Clicking the
  // name opens that node's own article in the modal, leaving the tree
  // untouched. The root is clickable too, so # anchors are ignored here.
  $('#tree').on('click', '.jstree-anchor', function (e) {
    var node = $('#tree').jstree('get_node', this);
    if (!node || !node.id) return; // root: no article of its own
    e.preventDefault();
    openArticle('/' + node.id + '/');
  });
});
