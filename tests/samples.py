"""Made-up secrets, put together here so that no scanner takes these files for a leak."""

SECRETS = {
    "github-token": "ghp_" + "a1B2" * 9,
    "github-token (new)": "github_pat_" + "a1B2c3" * 10,
    "anthropic-key": "sk-ant-" + "api03-" + "Ab1-" * 12,
    "openai-key": "sk-" + "proj-" + "Ab1_" * 12,
    "google-key": "AIza" + "Sy4_x" * 7,
    "aws-key": "AKIA" + "ABCD1234" * 2,
    "slack-token": "xoxb-" + "1234567890-" + "abcDEF",
    "jwt": "eyJ" + "hbGciOi9" + "." + "eyJ" + "zdWIiOi1" + "." + "c2lnbmF0dXJl",
    "bearer": "q8Zk2" * 5,
    "password": "hunter2" + "hunter2",
    "url-password": "s3cr3t" + "pw",
    "private-key": "MIIEow" + "IBAAKCAQEA",
}
AROUND = {
    "bearer": "Authorization: Bearer {}",
    "password": 'DB_PASSWORD="{}"',
    "url-password": "postgres://me:{}@host/db",
    "private-key": "-----BEGIN RSA " + "PRIVATE KEY-----\n{}\n-----END RSA " + "PRIVATE KEY-----",
}


def kind_of(name: str) -> str:
    return name.split(" ")[0]


def planted(name: str) -> str:
    """The secret as it would stand in a text."""
    return AROUND.get(name, "{}").format(SECRETS[name])
