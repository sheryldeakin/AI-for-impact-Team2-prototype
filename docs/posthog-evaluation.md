# PostHog Evaluation — Usability Testing

**Project:** Indiana Supreme Court Protection Order Filing Prototype

**Contributor:** Monal Akash Singh

## 1. Objective

Evaluate PostHog as a potential behavioral analytics tool to understand how petitioners interact with the protection-order filing application.

The evaluation focuses on the following project requirements:

- Average length of incident descriptions.
- Average time to complete the petition form.
- Starting and stopping points.
- Incomplete petition attempts.
- Automated user testing.

## 2. PostHog Capabilities

PostHog provides product analytics, custom event tracking, funnel analysis, user paths, session recordings, and centralized reporting. These capabilities could help identify navigation difficulties and form abandonment patterns.

Custom events would be required to accurately capture incident description lengths and active petition completion times.

## 3. Existing Implementation

A privacy-preserving analytics solution was developed within the existing prototype using JavaScript.

The implementation includes:

- Average incident word and character counts.
- Average active form completion time.
- Starting and stopping section analytics.
- Completed and incomplete petition attempts.
- Completion rates.
- Dashboard visualizations.
- Automated analytics and browser testing.

## 4. Testing Results

The implementation was validated using Node.js unit tests and Playwright browser testing.

- Automated analytics unit tests: 10 passed, 0 failed.
- Automated browser testing scenarios: 2 passed.
- Incident description test: 11 words and 71 characters.
- Automated form completion time: 9 seconds.
- Starting and incomplete attempt detection: Passed.

The automated completion time reflects scripted browser execution and should not be interpreted as human usability testing time.

## 5. Privacy Considerations

Protection-order petitions may contain highly sensitive personal information. The current analytics implementation collects numerical statistics and predefined section identifiers rather than retaining incident narratives or personal identifiers in the analytics.

A future PostHog integration would require disabling unnecessary automatic data collection, reviewing event payloads, restricting access, and establishing appropriate retention and consent policies.

Session recording should not be enabled for actual petitioners without specific authorization and a privacy assessment.

## 6. Limitations

The existing solution stores analytics within the current browser tab. Refreshing or closing the application clears these statistics.

Incident description lengths are recorded upon submission, and incomplete attempts are detected through explicit stopping events such as restarting or logging out.

PostHog could provide centralized analytics across multiple testing sessions, subject to privacy approval.

## 7. Recommendation

Retain the existing privacy-preserving analytics solution for the current prototype.

PostHog should be considered for future centralized analytics if additional cross-session reporting is required. Any integration should initially be restricted to synthetic usability testing data and approved by the project team.

PostHog was evaluated through its official documentation. No external PostHog integration was deployed during this implementation.

## References

PostHog. (n.d.). Capturing events. https://posthog.com/docs/product-analytics/capture-events

PostHog. (n.d.). Autocapture. https://posthog.com/docs/product-analytics/autocapture

PostHog. (n.d.). Funnels. https://posthog.com/docs/product-analytics/funnels

PostHog. (n.d.). Sessions. https://posthog.com/docs/data/sessions

PostHog. (n.d.). User paths. https://posthog.com/docs/product-analytics/paths