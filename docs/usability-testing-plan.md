# Human Usability Testing Plan

**Project:** Indiana Supreme Court Protection Order Filing Prototype

**Contributor:** Monal Akash Singh

## 1. Testing Objective

The objective is to understand how first-time users interact with the protection-order petition form, identify usability barriers, and evaluate whether the interactive guide helps participants navigate the filing process independently.

The testing combines qualitative observations with automatically collected behavioral statistics.

## 2. Testing Methodology

Following the usability testing methodology discussed in class, the testing process consists of three principles:

- **You give — A goal, not a path:** Provide participants with a realistic fictional situation without explaining which buttons to click.
- **They do — Think aloud:** Participants verbalize what they see, expect, and find confusing while completing the task.
- **You learn — Where it breaks:** Observe pauses, wrong turns, workarounds, navigation difficulties, and incomplete attempts.

Moderated usability testing will be used to observe participant behavior and ask neutral follow-up questions when necessary.

## 3. Target Participants

The proposed initial testing group consists of five adult volunteers unfamiliar with the prototype. Participants will simulate first-time petitioners using fictional scenarios.

No actual protection-order experience or personal disclosure is required.

## 4. Participant Instructions

This activity evaluates the application, not your abilities.

Please attempt to complete the assigned task independently. While using the application, explain what you are thinking, what you expect to happen, and anything you find confusing.

Use fictional information only. Do not provide actual names, addresses, contact details, or personal experiences.

You may stop participating at any time.

## 5. Testing Scenarios

### Scenario 1 — Complete a petition

Imagine that a former partner repeatedly contacts you despite your request to stop. You want to prepare a protection-order petition using the prototype.

Your goal is to prepare and submit a fictional petition.

**Evaluation focus:** Form completion, incident description length, completion time, and navigation behavior.

### Scenario 2 — Seek clarification

Imagine you are preparing a petition but are unsure what information the court requires about the other person.

Your goal is to understand what information is required and continue preparing the petition.

**Evaluation focus:** Interactive guide usage, comprehension, confusion, and navigation difficulties.

### Scenario 3 — Incomplete petition

Imagine you begin preparing a petition but realize that you need additional fictional information before continuing.

Your goal is to determine how to handle the incomplete petition.

**Evaluation focus:** Stopping sections, incomplete attempts, and understanding of available options.

## 6. Moderator Guidelines

The moderator should observe without directing participants through the form.

Suggested neutral prompts:

- What are you thinking right now?
- What did you expect to happen?
- What are you looking for?
- What does this question mean to you?
- What would you do next?

Record any assistance provided, significant pauses, incorrect navigation, confusion, and reasons for stopping.

## 7. Automatically Collected Metrics

The implemented analytics system collects:

- Number of incident descriptions.
- Average incident description word count.
- Average incident character count.
- Average active form completion time.
- Forms started and completed.
- Incomplete attempts.
- Forms in progress.
- Completion rate among ended attempts.
- Starting and stopping sections.
- Time spent on each petition section.
- Help button usage and backtracking.

The analytics system does not retain actual incident narratives or personal identifiers.

## 8. Participant Observation Template

| Participant | Scenario | Completion time | Incident words | Starting section | Stopping section | Completed? | Observed difficulties |
|---|---|---|---|---|---|---|---|
| P01 | | | | | | | |
| P02 | | | | | | | |
| P03 | | | | | | | |
| P04 | | | | | | | |
| P05 | | | | | | | |

Human testing results will be recorded after the participant sessions.

## 9. Completed Automated Testing Results

The analytics implementation has been validated through automated unit tests and browser-based testing.

| Test category | Result |
|---|---|
| Analytics unit tests | 10 passed, 0 failed |
| Automated browser scenarios | 2 passed |
| Incident description word count | 11 words — passed |
| Incident character count | 71 characters — passed |
| Automated completion time | 9 seconds |
| Starting attempt detection | Passed |
| Incomplete attempt detection | Passed |
| Pause and resume calculation | Passed in unit testing |
| Restart behavior | Passed in unit testing |

Automated browser testing confirms the functionality of the analytics system. The automated completion time is not representative of human completion time.

## 10. Privacy and Ethical Considerations

All testing will use synthetic information. Participants will not be asked to disclose personal experiences or sensitive legal information.

The implemented analytics retain numerical statistics and predefined section identifiers rather than personal information.

PostHog was evaluated as a potential analytics platform. The current prototype retains its local analytics implementation to avoid unnecessary external data transmission.

## 11. Current Limitations

- Analytics are retained within the current browser tab.
- Refreshing or closing the application clears the statistics.
- Incident description lengths are recorded upon submission.
- Incomplete attempts are detected through explicit stopping events, such as restarting or logging out.
- Automated testing does not replace human think-aloud usability testing.
- Human participant results have not yet been collected.

## 12. Expected Outcomes

The usability testing process will help identify difficult questions, confusing navigation, sections requiring additional guidance, and reasons for incomplete petitions.

Combining automated behavioral metrics with human observations will provide evidence-based recommendations for improving the protection-order filing experience.