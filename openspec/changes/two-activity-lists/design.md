# Design

## D1 The logbook is a query, not a new log
It reads the audit events and the runs of the `sync` job. Nothing new is stored, so nothing needs migrating. A table in core gives every audit code its kind or leaves it out by name; a test compares it with the list of codes, so a new code cannot be forgotten.

## D2 What is left out
Events of the assistant or a job that applied or proposed something with an item are left out, by code and actor. The same code by a person stays. Settings that autodo changed itself (asking first after put backs) stay, under Settings.

## D3 Whole days
An answer holds whole days until it has at least 100 lines, and says where the older days start. That keeps the lines that count per day (backups, fetches) right across answers.

## D4 The receipt holds every action
Tools without a place (events, facts, subscriptions, categories) were only in What I did. They come onto the receipt, under All, so they can still be put back. The numbers on Today keep counting Mail, Papers and Money only.

## Ports and adapters
The store port gets a read for audit events by codes and by time. Core holds the kinds and the grouping per day, and knows no integration. No data leaves the machine.
