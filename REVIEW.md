# Before you approve the screenshot, change the data

Use this review prompt with a coding agent on a list or table. Replace the example product rules with your own. The fixtures are synthetic. Disable real mutations.

> Read the component and the product brief. Identify the stable record key, the important action, supported statuses and the intended visual hierarchy. Separate product decisions we have made from assumptions we still need to resolve.
>
> Before editing, render the same component with the following four changes. Capture the smallest reproducible failure and provide a control. Preserve the record order unless the task specifically asks to change it.
>
> 1. **Add an unfamiliar status.** Compare it with a known success and a known exception. Preserve the exact status text. Verify the approved fallback using text, icons and style. Flag a positive default only if it conflicts with the product policy.
> 2. **Change the mix.** Show zero, one and seven exceptions out of eight. Which action matters now? If the same action repeats, consider a summary for the group and less emphasis on per-row controls. Leave subjective decisions for human review.
> 3. **Repeat a name.** Keep IDs distinct. Inspect the accessible names of the actions in isolation and in row context. Preserve the visible verb. Add meaningful distinguishing information where needed. Verify the label against the correct row.
> 4. **Refresh before the click.** Choose the centre of one action. Save the original ID and screen coordinates. Redraw once with unchanged data, then with longer labels above the action. Click at the saved coordinates after layout settles. Separately click by the intended ID. Report same record, different record or no action. Use a short and a wide viewport.
>
> Repair only the failing behaviour. Rerun the same checks and a held-out fixture. Report truncation, lost density or extra steps introduced by the repair. Provide the before and after screens, relevant code and actual results. Distinguish machine observations from user feedback.

## The question to keep asking

When this input changes, what should move, what should change meaning, and what must stay attached to the same record?
