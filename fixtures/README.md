# Fixture provenance

The JSON fixtures are original synthetic examples authored for SecurityAtlas and dedicated to the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). They contain fictional identifiers and no production data. Sources in the records describe AWS semantics. They supply no dataset. The expected outcomes encode the documented rules and are independently specified in each fixture. The parametrized `test_case_decisions` test uses each case slug as its test ID.

The examples assume a single AWS account, bucket-owner-enforced S3 Object Ownership, an IAM user, and an ordinary S3 object read. The model omits Organizations policies, endpoint policies, access points, ACLs, public access controls, KMS, and session policies. The fixtures are not live AWS experiments.
