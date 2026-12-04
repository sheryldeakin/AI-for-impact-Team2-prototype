/* Privacy-preserving analytics for the clerk dashboard.
   Only numerical statistics and predefined question labels
   are collected. No incident narratives or personal
   information are stored in the analytics. */

(function (root) {
  "use strict";

  function create(now) {
    now = now || function () { return Date.now(); };

    var S, cur, t0;
    var currentFormMs, formActive, lastFormPart, firstFormStep;

    function reset() {
      S = {
        // Existing dashboard statistics
        partMs: {},
        help: 0,
        back: 0,
        unknown: {},
        sent: 0,
        sentClean: 0,
        flagged: {},
        returned: 0,
        channel: { email: 0, text: 0, none: 0 },

        // Task 1: Incident description length
        incidentCount: 0,
        incidentWords: 0,
        incidentChars: 0,

        // Task 2: Form completion time
        completedForms: 0,
        completionTotalMs: 0,

        // Task 3: Starting and stopping points
        formsStarted: 0,
        startParts: {},
        stopParts: {}
      };

      cur = null;
      t0 = null;
      currentFormMs = 0;
      formActive = false;
      lastFormPart = null;
      firstFormStep = null;
    }

    function flush() {
      var timeNow = now();

      if (cur !== null && t0 !== null) {
        var elapsed = Math.max(0, timeNow - t0);

        S.partMs[cur] =
          (S.partMs[cur] || 0) + elapsed;

        if (formActive) {
          currentFormMs += elapsed;
        }
      }

      t0 = cur !== null ? timeNow : null;
    }

    function bump(map, key) {
      map[key] = (map[key] || 0) + 1;
    }

    function ranked(map) {
      return Object.keys(map)
        .map(function (k) {
          return [k, map[k]];
        })
        .sort(function (a, b) {
          return b[1] - a[1] ||
            (a[0] < b[0] ? -1 : 1);
        });
    }

    function clearAttempt() {
      currentFormMs = 0;
      formActive = false;
      lastFormPart = null;
      firstFormStep = null;
      cur = null;
      t0 = null;
    }

    function endIncompleteForm() {
      flush();

      if (formActive && lastFormPart !== null) {
        bump(S.stopParts, lastFormPart);
      }

      clearAttempt();
    }

    reset();

    return {
      reset: reset,

      // End an incomplete attempt when starting over
      restartForm: endIncompleteForm,

      // Explicitly end an incomplete testing attempt
      stopForm: endIncompleteForm,

      // Record starting section and latest section
      part: function (k, stepId) {
        if (!Number.isInteger(k) || k < 0 || k > 5) {
          return;
        }
        
        // Use actual petition step IDs.
        var pageId = typeof stepId === "string"
          ? stepId
          : String(k);
        
        if (!formActive) {
          formActive = true;
          currentFormMs = 0;
          firstFormStep = pageId;
          S.formsStarted += 1;
          bump(S.startParts, pageId);
        }
        
        lastFormPart = pageId;
        
        // Preserve existing section-level timing.
        if (k === cur) return;
        
        flush();
        cur = k;
        t0 = now();
      },

      // Pause timing without ending the attempt
      pause: function () {
        flush();
        cur = null;
        t0 = null;
      },

      // Existing behavior counters
      help: function () {
        S.help += 1;
      },

      back: function () {
        S.back += 1;
      },

      unknown: function (title) {
        bump(S.unknown, title);
      },

      // Record numerical incident lengths only
      recordIncident: function (words, chars) {
        if (!Number.isInteger(words) || words <= 0 ||
            !Number.isInteger(chars) || chars <= 0) {
          return;
        }

        S.incidentCount += 1;
        S.incidentWords += words;
        S.incidentChars += chars;
      },

      // Record submitted petitions
      sent: function (flags, prefs) {
        flush();

        if (formActive) {
          S.completedForms += 1;
          S.completionTotalMs += currentFormMs;
        }

        clearAttempt();

        // Preserve the original submission statistics
        S.sent += 1;

        if (!flags || !flags.length) {
          S.sentClean += 1;
        }

        (flags || []).forEach(function (f) {
          bump(S.flagged, f.title);
        });

        bump(
          S.channel,
          prefs && prefs.email
            ? "email"
            : prefs && prefs.text
              ? "text"
              : "none"
        );
      },

      returned: function () {
        S.returned += 1;
      },

      // Return the current individual run before it ends.
      currentRun: function () {
        flush();
        if (!formActive) return null;
        return {
          first_step_id: firstFormStep,
          last_step_id: lastFormPart,
          seconds_spent: Math.round(currentFormMs / 1000)
        };
      },
      // Return statistics for the dashboard
      snapshot: function () {
        flush();

        var parts = [0, 1, 2, 3, 4, 5]
          .map(function (k) {
            return Math.round(
              (S.partMs[k] || 0) / 1000
            );
          });

        var incompleteForms = Object.keys(S.stopParts)
          .reduce(function (total, key) {
            return total + S.stopParts[key];
          }, 0);

        return {
          // Task 1: Incident description statistics
          incidentCount: S.incidentCount,
          incidentWords: S.incidentWords,
          incidentChars: S.incidentChars,

          avgIncidentWords: S.incidentCount > 0
            ? Math.round(
                S.incidentWords / S.incidentCount
              )
            : 0,

          avgIncidentChars: S.incidentCount > 0
            ? Math.round(
                S.incidentChars / S.incidentCount
              )
            : 0,

          // Task 2: Average completion time
          completedForms: S.completedForms,

          avgCompletionSeconds: S.completedForms > 0
            ? Math.round(
                S.completionTotalMs /
                S.completedForms / 1000
              )
            : 0,

          // Task 3: Starting and stopping points
          formsStarted: S.formsStarted,
          incompleteForms: incompleteForms,
          activeForms: formActive ? 1 : 0,

          startParts: ranked(S.startParts),
          stopParts: ranked(S.stopParts),

          lastFormPart: lastFormPart,

          completionRate:
            S.completedForms + incompleteForms > 0
              ? Math.round(
                  S.completedForms /
                  (S.completedForms + incompleteForms)
                  * 100
                )
              : 0,

          // Existing dashboard statistics
          partSeconds: parts,

          totalSeconds: parts.reduce(
            function (a, b) {
              return a + b;
            }, 0
          ),

          help: S.help,
          back: S.back,
          unknown: ranked(S.unknown),

          unknownTotal: ranked(S.unknown).reduce(
            function (a, r) {
              return a + r[1];
            }, 0
          ),

          sent: S.sent,
          sentClean: S.sentClean,
          flagged: ranked(S.flagged),
          returned: S.returned,

          channel: [
            ["Email", S.channel.email],
            ["Text message", S.channel.text],
            ["No updates chosen", S.channel.none]
          ]
        };
      }
    };
  }

  var api = { create: create };

  root.METRICS = api;

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }

})(typeof window !== "undefined" ? window : this);