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
      check_callback: true
    },
    plugins: ['wholerow', 'types'],
    types: {
      'default': { 'icon': 'jstree-folder' },
      'file':    { 'icon': 'jstree-file' }
    }
  });
  // Handle clicks directly on the anchor so they fire on EVERY click, even when
  // the node is already selected (jsTree skips select_node in that case).
  $('#tree').on('click', 'a', function (e) {
    e.preventDefault();
    var node = $('#tree').jstree('get_node', this);
    if (!node || !node.id) return;
    if (node.type === 'file' && node.a_attr && node.a_attr.href) {
      openArticle(node.a_attr.href);
    } else {
      $('#tree').jstree('toggle_node', this);
    }
  });
});
