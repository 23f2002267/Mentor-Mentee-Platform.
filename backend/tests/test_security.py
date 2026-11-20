"""Passwords are stored as salted scrypt hashes and checked safely."""

from app.core.security import hash_password, verify_password


def test_correct_password_matches():
    stored = hash_password("correct horse battery")

    assert stored.startswith("scrypt$")
    assert verify_password("correct horse battery", stored)


def test_wrong_password_does_not_match():
    assert not verify_password("wrong", hash_password("correct horse battery"))


def test_same_password_gets_a_different_salt_each_time():
    assert hash_password("same password") != hash_password("same password")


def test_accounts_without_a_password_never_match():
    assert not verify_password("anything", None)
    assert not verify_password("anything", "")


def test_damaged_hashes_never_match():
    assert not verify_password("anything", "not a hash")
    assert not verify_password("anything", "bcrypt$1$2$3$c2FsdA==$aGFzaA==")
    assert not verify_password("anything", "scrypt$x$8$5$c2FsdA==$aGFzaA==")
