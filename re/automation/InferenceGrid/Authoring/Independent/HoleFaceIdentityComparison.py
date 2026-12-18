# SPDX-License-Identifier: MIT
"""Compare caller-verified native face receipts without assigning archive occurrences."""
import base64
import binascii
from hashlib import sha256


def _token(ref):
    if not isinstance(ref, dict) or ref.get("status") != "observed":
        raise ValueError("native persistent reference unavailable")
    token = ref.get("token")
    if not isinstance(token, str) or not token or len(token) > 16384:
        raise ValueError("invalid native persistent reference")
    try:
        raw = base64.b64decode(token, validate=True)
    except (ValueError, binascii.Error):
        raise ValueError("invalid native persistent reference") from None
    if not raw or base64.b64encode(raw).decode("ascii") != token:
        raise ValueError("invalid native persistent reference")
    return token


def _selection(sample, sketch_name):
    native = sample["native"]
    sketches = [s for s in native["sketches"] if s.get("name") == sketch_name]
    if len(sketches) != 1:
        raise ValueError("native sketch is absent or ambiguous")
    identity = sketches[0].get("support_face_identity")
    if not isinstance(identity, dict) or identity.get("status") != "measured" or identity.get("support_type") != 2:
        raise ValueError("native face identity unavailable")
    if (identity.get("owner_scope") != "current_native_feature" or identity.get("identity_scope") != "same_document_same_capture"
            or identity.get("archive_occurrence") is not None or identity.get("native_to_archive_correspondence") != "not_established"):
        raise ValueError("native face identity scope differs")
    owner = (identity.get("feature_name"), identity.get("feature_type"))
    if any(not isinstance(value, str) or not value for value in owner):
        raise ValueError("native face owner unavailable")
    faces = identity.get("faces")
    if not isinstance(faces, list) or not 1 <= len(faces) <= 256:
        raise ValueError("native face enumeration unavailable")
    selected = identity.get("selected_face_index")
    if type(selected) is not int or not 0 <= selected < len(faces):
        raise ValueError("native selected index invalid")
    if any(not isinstance(face, dict) or type(face.get("index")) is not int or face["index"] != i
           or type(face.get("is_selected")) is not bool for i, face in enumerate(faces)):
        raise ValueError("native face enumeration invalid")
    if [i for i, face in enumerate(faces) if face["is_selected"]] != [selected]:
        raise ValueError("native selected face is ambiguous")
    tokens = [_token(face.get("reference")) for face in faces]
    token = _token(identity.get("selected_reference"))
    if len(set(tokens)) != len(tokens) or tokens[selected] != token:
        raise ValueError("native face reference is ambiguous")
    return owner, token, tokens, selected


def Compare(case, sketch_name):
    """Consume an already claim-verified Receipt; never qualify a typed occurrence."""
    try:
        if not isinstance(sketch_name, str) or not sketch_name:
            raise ValueError("sketch name unavailable")
        samples = case["samples"]
        if not isinstance(samples, list) or len(samples) < 2:
            raise ValueError("multiple reopened saves required")
        files, sources, checkpoints, builds = set(), set(), set(), set()
        rows = []
        for sample in samples:
            raw, source, file = sample["raw"], sample["source"], sample["file"]
            if not isinstance(raw, bytes) or sha256(raw).hexdigest() != source or not isinstance(file, str) or not file:
                raise ValueError("saved source pin differs")
            if any(not isinstance(sample[key], str) or not sample[key] for key in ("checkpoint", "build")):
                raise ValueError("capture or build pin unavailable")
            files.add(file); sources.add(source); checkpoints.add(sample["checkpoint"]); builds.add(sample["build"])
            owner, token, tokens, index = _selection(sample, sketch_name)
            rows.append(dict(file=file, source=source, owner=owner, token=token, tokens=tokens, index=index))
        if len(files) != len(samples) or len(sources) != len(samples) or len(checkpoints) != 1 or len(builds) != 1:
            raise ValueError("reopened saves are duplicate or from different captures")
        if len({row["owner"] for row in rows}) != 1:
            raise ValueError("native current owner differs")
        first = rows[0]["token"]
        return dict(status="observed", scope="caller_verified_receipt", sketch_name=sketch_name,
                    native_owner=dict(name=rows[0]["owner"][0], type=rows[0]["owner"][1]),
                    phases=[dict(file=row["file"], source=row["source"], selected_face_index=row["index"],
                                 selected_reference_matches_first=row["token"] == first,
                                 first_reference_present=first in row["tokens"]) for row in rows],
                    archive_occurrence=None, native_to_archive_correspondence="not_established",
                    cross_save_identity="not_established")
    except (KeyError, TypeError, ValueError) as error:
        return dict(status="held", reason=str(error), archive_occurrence=None,
                    native_to_archive_correspondence="not_established", cross_save_identity="not_established")
