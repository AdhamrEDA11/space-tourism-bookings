# Corrections log

## 10 December 2026

### Analysis & Design, 44 pages

| Where | Originally said | Corrected proof | Why |
| --- | --- | --- | --- |
| pp. 3, 21, 37, 43, repeat-flight share | 57.3% of passengers have flown before; p. 43 described the repeat-flight share and the report card values as screenshot-only | 57.66% of bookings were made by repeat passengers, computed as 5,201 divided by 9,020. The card values remain screenshot-only | The numerator counts booking rows, not unique people. The full extract has 400 distinct names. The repeat share can be recomputed; the screenshot does not verify the DAX behind the cards. |
| p. 20, `days_before_launch` | 0 to 899 days, median 448 | 15 to 899 days, median 448 | The cleaned lead-time minimum is 15 days; the maximum and median are unchanged. |
| p. 34, bookings line | The axis runs from January 2024 to December 2026; the 36 visible months were compared with the whole card total | The scrollable axis spans 2024 to 2035, 144 monthly points. The screenshot shows the start; the full chart total cannot be checked from that screenshot | The visible months are not the full denominator. The original screenshot and source caption are preserved. |
