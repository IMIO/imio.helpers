// fix for Firefox bug that is not able to print a fieldset on several pages, see https://bugzilla.mozilla.org/show_bug.cgi?id=471015
// we replace <fieldset> by <div class="fieldset"> for the printing process.  Grabbed from https://stackoverflow.com/a/14237116
$(window).bind('beforeprint', function(){
    $('fieldset').each(
        function(item)
        {
            $(this).replaceWith($('<div class="fieldset">' + this.innerHTML + '</div>'));
        }
    );
});
$(window).bind('afterprint', function(){
    $('div.fieldset').each(
        function(item)
        {
            $(this).replaceWith($('<fieldset>' + this.innerHTML + '</fieldset>'));
        }
    );
});

// currently displaying a faceted navigation?
function has_faceted() {
  return Boolean($("div#faceted-form").length);
}

// ajax call managing a call to a given p_view_name and reload taking faceted into account
function callViewAndReload(baseUrl, view_name, params, force_faceted=false, onsuccess=null, ask_confirm=false, confirm_msg='are_you_sure') {

  // confirm_msg must exist or it will break
  if ((ask_confirm === false) || confirm(window.eval(confirm_msg)))
  {
    redirect = '0';
    if (!force_faceted && !has_faceted()) {
      redirect = '1';
    }
    $.ajax({
      url: baseUrl + "/" + view_name,
      data: params,
      dataType: 'html',
      cache: false,
      async: true,
      success: function(data) {
          // reload the faceted page if we are on it, refresh current if not
          if ((redirect === '0') && !(data)) {
              Faceted.URLHandler.hash_changed();
          }
          else {
              if (onsuccess) {
                  return onsuccess(data);
              } else {
                  window.location.href = data;
                  }
          }
      },
      error: function(jqXHR, textStatus, errorThrown) {
        /*console.log(textStatus);*/
        window.location.href = window.location.href;
        }
      });
  }
}

// return the canonical url in JS, so the URL of the main object, useful when on a view
function canonical_url() {
  return $("link[rel='canonical']").attr('href');
}

// used to show/hide details
function toggleDetails(id, toggle_parent_active=true, parent_tag=null, load_view=null, base_url=null, toggle_type='slide') {
  tag = $('#' + id);
  if (toggle_type == 'slide') {
    tag.slideToggle(200);
  } else {tag.fadeToggle(200);}
  if (toggle_parent_active) {
    if (!parent_tag) {
      parent_tag = tag.prev()[0];
    }
    parent_tag.classList.toggle("active");
  }
  if (load_view) {
    inner_content_tag = $('div.collapsible-inner-content', tag);
    if (inner_content_tag.length && !inner_content_tag[0].dataset.loaded) {
      loadContent(inner_content_tag[0], load_view, async=true, base_url, event_name="toggle_details_ajax_success");
    }
  }
}

// Information popups. The user can close them with a click outside.
function infoOverlays(tag=null) {
    var links = $('a.link-overlay-info', tag);
    if ($.fn.prepOverlay) {  // Plone 4
        links.prepOverlay({
            subtype: 'ajax',
            closeselector: '[name="form.buttons.cancel"]',
        });
    } else {  // Plone 6
        imio_modal(links, {closeOnBackdrop: true});
    }
}
// function that will expand a collapsible if asked thru request parameter
function expandCollapsible() {
  let searchParams = new URLSearchParams(window.location.search);
  expand_collapsibles = searchParams.getAll('expand-collapsible');
  for (let i = 0; i < expand_collapsibles.length; i++) {
    label_tag = $('div#' + expand_collapsibles[i])[0].click();
  }
}
// function called when a loadContent is done (thru a toggleDetails for example)
function initInfoOverlays(event) {
    infoOverlays(event.tag);
}

$(document).ready(function () {
    expandCollapsible();
    infoOverlays();
});
$(document).on('toggle_details_ajax_success', initInfoOverlays);


function loadContent(tag, load_view, async=true, base_url=null, event_name=null) {
    // load content in the collapsible-inner-content div
    var url = base_url || canonical_url();
    url = url + '/' + load_view;
    $.ajax({
      url: url,
      dataType: 'html',
      data: {},
      cache: false,
      async: async,
      success: function(data) {
        tag.innerHTML = data;
        tag.dataset.loaded = true;
        /* trigger event when ajax success, this let's register some JS
         * initialization in returned HTML */
        if (event_name) {
          $.event.trigger({
              type: event_name,
              tag: tag});
        }
      },
      error: function(jqXHR, textStatus, errorThrown) {
        /*console.log(textStatus);*/
        window.location.href = window.location.href;
        }
    });
}

function setoddeven() {
  var tbody = $(this);
  // jquery :odd and :even are 0 based
  tbody.find('tr').removeClass('odd').removeClass('even')
  .filter(':odd').addClass('even').end()
  .filter(':even').addClass('odd');
}

// make jQuery ajax support 'binary' dataType
$.ajaxTransport("+binary", function (options, originalOptions, jqXHR) {
    // check for conditions and support for blob / arraybuffer response type
    if (window.FormData && ((options.dataType && (options.dataType == 'binary')) || (options.data && ((window.ArrayBuffer && options.data instanceof ArrayBuffer) || (window.Blob && options.data instanceof Blob))))) {
        return {
            // create new XMLHttpRequest
            send: function (headers, callback) {
                // setup all variables
                var xhr = new XMLHttpRequest(),
                    url = options.url,
                    type = options.type,
                    async = options.async || true,
                    // blob or arraybuffer. Default is blob
                    dataType = options.responseType || "blob",
                    data = options.data || null,
                    username = options.username || null,
                    password = options.password || null;

                xhr.addEventListener('load', function () {
                    var data = {};
                    data[options.dataType] = xhr.response;
                    // make callback and send data
                    callback(xhr.status, xhr.statusText, data, xhr.getAllResponseHeaders());
                });

                xhr.open(type, url, async, username, password);

                // setup custom headers
                for (var i in headers) {
                    xhr.setRequestHeader(i, headers[i]);
                }

                xhr.responseType = dataType;
                xhr.send(data);
            },
            abort: function () {
                jqXHR.abort();
            }
        };
    }
});

function submitFormHelper(onsuccess=submitFormHelperOnsuccessDefault, onerror=null) {
    $('input#form-buttons-apply').click(function(event) {
      event.preventDefault();
      // store the editor content into the related textarea widget so it is submitted
      if (window.tinymce) { tinymce.triggerSave(); }  // Plone 6
      if (window.CKEDITOR) {  // Plone 4
        textareas = $('textarea.ckeditor_plone', this.form);
        textareas.each(function() {this.value = CKEDITOR.instances[this.name].getData();});
      }
      // retrieve form data
      data = $(this.form).serializeArray();
      // buttons are not included by serializeArray but we need it
      buttons = $("input[name^='form.buttons']", this.form);
      buttons.each(function() {data.push({name: this.name, value: this.value});});
      // include ajax_load meaning we are in an overlay
      data.push({name: "ajax_load", value: true});
      $.ajax( {
      type: 'POST',
      url: this.form.action,
      data: data,
      dataType: 'binary',
      processData: 'false',
      responseType: 'arraybuffer',
      cache: false,
      async: false,
      success: function(data, textStatus, request) {
        if (onsuccess) {
          return onsuccess(data, textStatus, request);
          }
      },
      error: function(jqXHR, textStatus, errorThrown) {
        if (onerror) {
          return onerror(data);
        }
        else {
          window.location.href = canonical_url();
        }
      },
    } );
  });
}

function submitFormHelperOnsuccessDefault(data, textStatus, request) {
  cancel_button = $('input#form-buttons-cancel');
  // download file if 'content-disposition' header found
  contentType = request.getResponseHeader('content-type');
  if (contentType && contentType.startsWith('application')) {
    data = new Uint8Array(data);
    // to be able to download the blob and set a correct filename
    // we need to add a fictious link (a), click on it then remove it...
    contentType = request.getResponseHeader('content-type');
    fileName = request.getResponseHeader('Content-Disposition').split("filename=")[1];
    var blob = new Blob([data], {type: contentType});
    var link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = fileName;
    document.body.appendChild(link);
    link.click();
    link.remove();
    cancel_button.click();
  } else {
    // close the overlay
    if (cancel_button) {
      cancel_button.click();
    }
    // reload faceted
    if (has_faceted()) {
      Faceted.URLHandler.hash_changed();
    } else {
        // window.location.reload(); will keep old values of selected checkboxes
        window.location.href = window.location.href;
    }
  }
}

function temp_disable_link(tag) {
    // avoid double clicks
    tag.style = "pointer-events:none;";
    setTimeout(function() {
        tag.style = "";
    }, 2000);
}

// override quickupload _addSelection to select elements in correct order.
// collective.quickupload is optional and its bundle can load after this one,
// so apply the override when the document is ready.
$(function() {
  if (typeof qq === 'undefined') {
    return;
  }
  qq.FileUploader.prototype._addSelection = function(files) {
        var valid = true;
        for (var i = 0; i < files.length; i++){
            if (!this._validateFile(files[i])){
                valid = false;
                break;
            }
        }
        if (valid){
            for (var i = 0; i < files.length; i++){
                this._addFile(files[i]);
            }
        }
  };
});

// function that will filter displayed elements from a text input
function filterByName(event, selector="span.option") {
  const searchTerm = event.target.value.trim().toLowerCase();
  const checkboxes = document.querySelectorAll(selector);

  checkboxes.forEach(function(checkbox) {
    checkbox.style.display = 'block';

    if (!checkbox.innerText.toLowerCase().includes(searchTerm)) {
      checkbox.style.display = 'none';
    }
  });
}

/* Plone 6 modals.
   imio_modal(elements, options) binds the plone-modal pattern to links.
   The modal loads the link target with ajax and shows the "#content" part.
   options:
   - content: selector of the part to show, default "#content"
   - submit: how the modal handles the forms it contains:
       "modal" (default): ajax submit, then close and refresh the page
       "helper": the page script binds the submit, see submitFormHelper
       "native": the browser submits the form
   - redirect: true follows the redirect of a successful submit,
       false (default) refreshes the current page or the faceted results
   - closeOnBackdrop: close when the user clicks outside, default false
   - afterRender(modal, element), shown(modal, element),
     hidden(modal, element): callbacks
   - modalOptions: extra plone-modal options */
function imio_modal_pattern() {
  var registry = window.__patternslib_registry;
  return registry ? registry['plone-modal'] : null;
}

// Refresh the faceted results when there are some, else reload the page.
function imio_modal_refresh() {
  if (typeof has_faceted === 'function' && has_faceted()) {
    Faceted.URLHandler.hash_changed();
  }
  else {
    window.location.href = window.location.href;
  }
}

// Return the element that opened the modal that contains element, or null.
function imio_modal_trigger(element) {
  var content = $(element).closest('.modal-content');
  return content.length ? (content.data('imio-modal-trigger') || null) : null;
}

function imio_modal_options(settings) {
  var actions = {};
  actions['[name="form.buttons.cancel"]'] = {modalFunction: 'hide'};
  var modalOptions = {
    content: settings.content,
    actions: actions,
    automaticallyAddButtonActions: settings.submit === 'modal',
    backdropOptions: {closeOnEsc: true, closeOnClick: settings.closeOnBackdrop},
    actionOptions: {
      displayInModal: false,
      reloadWindowOnClose: false,
      redirectOnResponse: settings.redirect,
      onSuccess: function () {
        if (!settings.redirect) { imio_modal_refresh(); }
      }
    }
  };
  return $.extend(true, modalOptions, settings.modalOptions);
}

function imio_modal_bind_events(modal, element, settings) {
  $(element).on('after-render.plone-modal.patterns', function () {
    var content = modal.$modalContent;
    content.data('imio-modal-trigger', element);
    // TinyMCE writes its content to the textarea before an ajax submit
    content[0].addEventListener('click', function (event) {
      if (window.tinymce && $(event.target).is('[type="submit"]')) {
        tinymce.triggerSave();
      }
    }, true);
    if (settings.afterRender) { settings.afterRender(modal, element); }
  });
  if (settings.shown) {
    $(element).on('shown.plone-modal.patterns', function () { settings.shown(modal, element); });
  }
  if (settings.hidden) {
    $(element).on('hidden.plone-modal.patterns', function () { settings.hidden(modal, element); });
  }
}

var IMIO_MODAL_DEFAULTS = {
  content: '#content',
  submit: 'modal',
  redirect: false,
  closeOnBackdrop: false,
  afterRender: null,
  shown: null,
  hidden: null,
  modalOptions: {}
};

function imio_modal(elements, options) {
  var Modal = imio_modal_pattern();
  if (!Modal) { return; }
  var settings = $.extend({}, IMIO_MODAL_DEFAULTS, options || {});
  $(elements).each(function () {
    var element = this;
    // bind once
    if (element.imio_modal) { return; }
    var modal = new Modal(element, imio_modal_options(settings));
    element.imio_modal = modal;
    imio_modal_bind_events(modal, element, settings);
  });
}

/* Open a modal with the response of a form posted with ajax.
   The batch actions use it: the form carries the selected uids. */
function imio_modal_form(form, options) {
  var Modal = imio_modal_pattern();
  if (!Modal) { return; }
  var settings = $.extend({}, IMIO_MODAL_DEFAULTS, {submit: 'helper'}, options || {});
  var data = $(form).serializeArray();
  data.push({name: 'ajax_load', value: new Date().getTime()});
  $.ajax({
    type: 'POST',
    url: form.action,
    data: data,
    dataType: 'html',
    cache: false,
    success: function (html) {
      // a link without target opens an empty modal that redraw() fills
      var trigger = document.createElement('a');
      trigger.href = '#';
      trigger.style.display = 'none';
      document.body.appendChild(trigger);
      var modal = new Modal(trigger, imio_modal_options(settings));
      imio_modal_bind_events(modal, trigger, settings);
      $(trigger).on('hidden.plone-modal.patterns', function () { trigger.remove(); });
      $(trigger).one('after-render.plone-modal.patterns', function () {
        modal.redraw(html, modal.options);
      });
      modal.show();
    },
    error: function () {
      window.location.href = window.location.href;
    }
  });
}
