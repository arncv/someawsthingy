# IAMScope model v1

Inputs declare a fictional account and its bucket. The evaluator assumes the user and bucket belong to that account. It accepts IAM user ARNs and `s3:GetObject` object requests in the declared bucket. Policy documents accept optional `Version` (2012-10-17) and `Id`, and statements with optional `Sid`, and only `Effect`, `Action`, and `Resource`. Bucket statements also require a single same-account IAM user ARN under `Principal.AWS`. Action and resource support strings or nonempty lists. Actions are matched case-insensitively. Object ARNs match exactly or by a trailing asterisk with literal characters preceding it. Object keys are case-sensitive.

1. Validate the full policy subset before calculating anything. Unsupported constructs, including conditions, negation, wildcard principals, role sessions, and actions outside the model, produce an unsupported result.
2. A matching explicit deny in any supplied policy wins.
3. A matching bucket grant directly to the user allows access even when the identity policy or its boundary lacks an allow.
4. Otherwise an identity allow grants access only when there is no boundary or the boundary also allows it.
5. Otherwise use implicit denial. The trace distinguishes a missing grant from a missing boundary allow.

This is a bounded, offline model. It does not discover attached policies, decide whether a supplied policy could be installed by AWS, or verify AWS behavior experimentally. See the [fixture assumptions](../fixtures/README.md), [AWS evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html) and [AWS permissions boundaries](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_boundaries.html). [Cloudsplaining](https://github.com/salesforce/cloudsplaining) and [Policy Sentry](https://github.com/salesforce/policy_sentry) provide further reading for defensive permission review.
