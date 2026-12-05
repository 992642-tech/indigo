export function setupLegacyJquery () {
  const Indigo = window.Indigo;

  // The legacy picker otherwise takes its language from English defaults.
  if ($.fn.selectpicker) {
    const options = {
      noneSelectedText: $t('Nothing selected'),
      noneResultsText: $t('No results matched {0}'),
      countSelectedText: $t('Selected {0}'),
      maxOptionsText: [$t('Selection limit {n}'), $t('Group selection limit {n}')],
      selectAllText: $t('Select all'),
      deselectAllText: $t('Deselect all'),
      doneButtonText: $t('Close')
    };
    Object.assign($.fn.selectpicker.Constructor.DEFAULTS, options);
    $('.selectpicker').selectpicker(options).selectpicker('refresh');
  }

  /**
   * This converts a jquery deferred into javascript promise/async function
   */
  Indigo.deferredToAsync = async function (deferred) {
    await new Promise((resolve, reject) => {
      deferred.then(resolve).fail(reject);
    });
  };

  // global error handler
  $(document)
    .ajaxError(function (event, xhr, settings, error) {
      let msg = xhr.statusText;
      if (xhr.responseJSON && xhr.responseJSON.detail) {
        msg = xhr.responseJSON.detail;
      }

      // 500-level status code?
      if (Math.trunc(xhr.status / 100) === 5) {
        Indigo.errorView.show($t('Something went wrong. Please try again.'));
      } else if (xhr.status === 405) {
        // method not allowed
        Indigo.errorView.show(msg);
      } else if (xhr.status === 403) {
        // permission denied
        if (Indigo.user.authenticated()) {
          Indigo.errorView.show($t("You aren't allowed to do that."));
        } else {
          Indigo.errorView.show($t('Please log in first.'));
        }
      } else if (xhr.status === 400) {
        let details;
        msg = $t('There was a problem with your request');

        if (xhr.responseJSON && _.isObject(xhr.responseJSON)) {
          details = '<ul>';
          details += _.map(xhr.responseJSON, function (val, key) {
            return '<li>' + key.replace('_', ' ') + ': ' + val + '</li>';
          }).join(' ');
          details += '</ul>';

          msg += ':';
        } else {
          msg += '.';
        }

        Indigo.errorView.show(msg, details);
      }
    })
    .ajaxStart(function (event) {
      Indigo.progressView.push();
    })
    .ajaxStop(function (event) {
      Indigo.progressView.pop();
    });
}
