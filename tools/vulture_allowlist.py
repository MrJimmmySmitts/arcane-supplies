"""Names vulture thinks unused, each checked by hand: what calls them, it can't see.

arcadekit calls a game's ``pressed`` and ``pointed``; the wares are an enum's
members, used by name in the rules or by going through them; arcadeshell's screens
call the keeper's host methods. Rewrite with
``python -m vulture src --min-confidence 60 --make-whitelist``, only after checking.
"""

_.pressed  # unused method (src\arcanesupplies\week\game.py)
_.pointed  # unused method (src\arcanesupplies\week\game.py)
_.SALVE  # unused variable (src\arcanesupplies\week\wares.py): a Ware
_.CRYSTAL  # unused variable (src\arcanesupplies\week\wares.py): a Ware
_.CHARM  # unused variable (src\arcanesupplies\week\wares.py): a Ware
_.SCROLL  # unused variable (src\arcanesupplies\week\wares.py): a Ware
_.OIL  # unused variable (src\arcanesupplies\week\wares.py): a Ware
_.TINCTURE  # unused variable (src\arcanesupplies\week\wares.py): a Ware
_.player  # unused method (src\arcanesupplies\keeper.py)
_.remember_variant  # unused method (src\arcanesupplies\keeper.py)
_.finished  # unused method (src\arcanesupplies\keeper.py)
_.prize_earned  # unused method (src\arcanesupplies\keeper.py)
_.say  # unused method (src\arcanesupplies\keeper.py)
_.takes  # unused method (src\arcanesupplies\drawing\parts.py): hudkit asks it
