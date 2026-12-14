"""Minimal CLI. Grows in later slices (menu, ask, atlas)."""
from __future__ import annotations

import argparse
import json

from . import corpus as store
from .answer import ask as ask_question
from .questions import Question, build_menu, from_text
from .sources import resolve
from .tribunal import Tribunal


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lantern")
    sub = parser.add_subparsers(dest="command", required=True)

    shelf = sub.add_parser("shelf", help="manage worlds (whole corpora)")
    shelf_sub = shelf.add_subparsers(dest="action", required=True)

    add = shelf_sub.add_parser("add", help="resolve and store a world")
    add.add_argument("ref", help="title of a public work, or path to a local file")

    listing = shelf_sub.add_parser("list", help="list stored worlds")
    listing.add_argument("--json", action="store_true")

    show = shelf_sub.add_parser("show", help="show one stored world")
    show.add_argument("corpus_id")

    menu = sub.add_parser("menu", help="deal questions for a world")
    menu.add_argument("--corpus", required=True)
    menu.add_argument("--n", type=int, default=12)
    menu.add_argument("--json", action="store_true")
    menu.add_argument("--no-snap", action="store_true", help="skip Snap ranking")
    menu.add_argument("--no-save", action="store_true", help="do not persist the deck")

    ask_cmd = sub.add_parser("ask", help="answer one question over the whole corpus")
    ask_cmd.add_argument("--corpus", required=True)
    group = ask_cmd.add_mutually_exclusive_group(required=True)
    group.add_argument("--question", help="your own question, in plain words")
    group.add_argument("--id", help="id from the last saved deck (q001...)")
    ask_cmd.add_argument("--json", action="store_true")

    wt = sub.add_parser("worktable", help="your own object and two folders of your own text, read together in one request")
    wt.add_argument("--object", help="file with the question or draft you are stuck on")
    wt.add_argument("--world1", help="folder of .txt/.md files (World 1)")
    wt.add_argument("--world2", help="folder of .txt/.md files (World 2)")
    wt.add_argument("--operation", help="read the three sources under one operation (see --list-operations)")
    wt.add_argument("--list-operations", action="store_true", help="print the eight operations and stop")
    wt.add_argument("--json", action="store_true")
    wt.add_argument("--dry-run", action="store_true", help="report the token estimate and stop; sends nothing")

    args = parser.parse_args(argv)

    if args.command == "worktable":
        from pathlib import Path

        from . import operations, worktable
        from .ownworlds import OwnWorldError, load_folder

        if args.list_operations:
            for op in operations.OPERATIONS:
                print(f"{op.key}\t{op.name}: {op.hint}")
            return 0
        if not (args.object and args.world1 and args.world2):
            raise SystemExit("worktable needs --object, --world1 and --world2 (or --list-operations).")
        if args.operation:
            try:
                args.operation = operations.get(args.operation).key
            except operations.UnknownOperation as error:
                raise SystemExit(str(error))
        try:
            text = worktable.check_input(Path(args.object).read_text(encoding="utf-8"))
            works = [load_folder(args.world1, "world1"), load_folder(args.world2, "world2")]
        except (OSError, ValueError) as error:
            raise SystemExit(str(error))
        estimate = (len(text) + sum(len(worktable.render(w)) for w in works) + len(worktable.PROMPT)) // worktable.CHARS_PER_TOKEN
        print(f"object {len(text):,} characters; world1 {len(works[0].units)} passages; world2 {len(works[1].units)} passages; about {estimate:,} tokens", flush=True)
        if estimate > worktable.CONTEXT_LIMIT_TOKENS:
            raise SystemExit(f"About {estimate:,} tokens is over the {worktable.CONTEXT_LIMIT_TOKENS:,} token limit.")
        if args.dry_run:
            return 0
        result = worktable.run(text, works, operation=args.operation)
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(f"{len(result['cards'])} cards kept, {result['dropped']} dropped, {result['tokens']:,} tokens read")
            for card in result["cards"]:
                print(f"\n{card['pairing']}")
                print(f"  you: {card['user_quote']['quote']}")
                for key in ("world1_quote", "world2_quote", "breaks"):
                    print(f"  {key}: [{card[key]['unit_id']}] {card[key]['quote']}")
                print(f"  question: {card['question']}")
        return 0

    if args.command == "menu":
        court = Tribunal(store.load(args.corpus))
        deck = build_menu(court, n=args.n, snap=not args.no_snap)
        payload = [q.__dict__ for q in deck]
        if not args.no_save:
            decks = store.store_root() / "decks"
            decks.mkdir(parents=True, exist_ok=True)
            (decks / f"{args.corpus}.json").write_text(
                json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
        if args.json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            for question in deck:
                score = f" p={question.curiosity}" if question.curiosity is not None else ""
                print(f"{question.id}\t[{question.family}]{score}\t{question.text}")
        return 0

    if args.command == "ask":
        court = Tribunal(store.load(args.corpus))
        if args.id:
            deck_path = store.store_root() / "decks" / f"{args.corpus}.json"
            if not deck_path.exists():
                raise SystemExit(f"no saved deck for {args.corpus}. Run: lantern menu --corpus {args.corpus}")
            deck = json.loads(deck_path.read_text(encoding="utf-8"))
            match = next((row for row in deck if row["id"] == args.id), None)
            if match is None:
                raise SystemExit(f"no question {args.id} in the saved deck")
            question = Question(**match)
        else:
            question = from_text(court, args.question)
        finding = ask_question(court, question)
        if args.json:
            print(json.dumps(finding.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(f"Q: {question.text}")
            print(f"verdict: {finding.verdict}")
            print(finding.prose)
            for citation in finding.citations:
                print(f"  - [{citation['unit_id']}] {citation['quote'][:120]}")
            if finding.computation is not None:
                data = finding.computation.to_dict()
                print(f"  computation: {data['family']} {json.dumps(data['value'])[:160]}")
                print(f"  denominator: {data['denominator']}")
            for reason in finding.reasons:
                print(f"  ! {reason}")
        return 0 if finding.verdict in ("verified", "partial") else 1

    if args.command == "shelf" and args.action == "add":
        corpus = resolve(args.ref)
        path = store.save(corpus)
        print(
            f"{corpus.id}\t{len(corpus.units)} units\t{corpus.token_estimate} tokens\t"
            f"{corpus.sha256[:16]}\t{path}"
        )
        return 0

    if args.command == "shelf" and args.action == "list":
        rows = []
        for corpus_id in store.list_ids():
            corpus = store.load(corpus_id)
            rows.append(
                {
                    "id": corpus.id,
                    "title": corpus.title,
                    "units": len(corpus.units),
                    "sections": len(corpus.sections),
                    "token_estimate": corpus.token_estimate,
                    "sha256": corpus.sha256,
                }
            )
        if args.json:
            print(json.dumps(rows, indent=2, ensure_ascii=False))
        else:
            for row in rows:
                print(
                    f"{row['id']}\t{row['title']}\t{row['units']} units\t"
                    f"{row['token_estimate']} tokens\t{row['sha256'][:16]}"
                )
        return 0

    if args.command == "shelf" and args.action == "show":
        corpus = store.load(args.corpus_id)
        print(json.dumps(
            {
                "id": corpus.id,
                "title": corpus.title,
                "source": corpus.source,
                "license": corpus.license,
                "unit_kind": corpus.unit_kind,
                "units": len(corpus.units),
                "sections": list(corpus.sections),
                "token_estimate": corpus.token_estimate,
                "sha256": corpus.sha256,
                "first_unit": corpus.units[0].id if corpus.units else None,
                "last_unit": corpus.units[-1].id if corpus.units else None,
            },
            indent=2,
            ensure_ascii=False,
        ))
        return 0

    return 2
