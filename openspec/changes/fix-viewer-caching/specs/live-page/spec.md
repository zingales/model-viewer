# Spec Delta

## Purpose

Lets the user open the viewer on their own devices over their private Tailscale network, and tells the truth about whether it can be reached.

## ADDED Requirements

### Requirement: Status tests the user's address
The `status` command SHALL request the page at the address the user was given, and SHALL report it as running only if that address answers.

#### Scenario: Everything works
- **WHEN** the page answers at its Tailscale address
- **THEN** `status` gives the address, who may open it, and that the address was tested

#### Scenario: Only this computer can reach it
- **WHEN** the page answers on this computer but not at its Tailscale address
- **THEN** `status` says other devices cannot open it, says how to repair it, and ends with an error code

#### Scenario: Page for this computer only
- **WHEN** the page was started with `--local`
- **THEN** `status` tests that local address and does not mention Tailscale problems

### Requirement: Start repairs an unreachable page
The `start` command SHALL restart a page that is running but does not answer at its address, keeping the same link and the same people allowed.

#### Scenario: Sharing has stopped
- **WHEN** the page runs on this computer, its Tailscale sharing has stopped, and `start` is run
- **THEN** the page is restarted and answers at the same address as before

#### Scenario: Repair does not work
- **WHEN** the address still does not answer after starting
- **THEN** `start` says so and ends with an error code instead of reporting success
