"""Choose whole-stack transfers, using original slot numbers throughout."""


def plan_stacks(stacks):
    if not isinstance(stacks, dict):
        raise ValueError("Input must be a dictionary")

    processed = {}
    for slot, (identity, qty, cap) in stacks.items():
        if not isinstance(slot, int) or not isinstance(identity, str) or \
           not isinstance(qty, int) or not isinstance(cap, int) or \
           isinstance(qty, bool) or isinstance(cap, bool) or \
           isinstance(slot, bool):
            raise ValueError("Invalid types in stack data")
        if qty <= 0 or cap <= 0 or qty > cap:
            raise ValueError("Invalid quantity or capacity constraints")

        key = (identity, cap)
        if key not in processed:
            processed[key] = []
        processed[key].append({'slot': slot, 'qty': qty, 'cap': cap})

    moves = []
    for key in sorted(processed.keys()):
        group = sorted(processed[key], key=lambda x: x['slot'])

        partials = [s for s in group if s['qty'] < s['cap']]

        if len(partials) <= 1:
            continue

        while len(partials) > 1:
            partials.sort(key=lambda x: (x['qty'], -x['slot']))
            smallest = partials[0]
            fullest = partials[-1]

            if smallest['slot'] == fullest['slot']:
                break

            free_space = fullest['cap'] - fullest['qty']
            transfer_amt = min(smallest['qty'], free_space)

            if transfer_amt > 0:
                moves.append((smallest['slot'], fullest['slot'], transfer_amt))
                smallest['qty'] -= transfer_amt
                fullest['qty'] += transfer_amt

            if smallest['qty'] == 0:
                partials.pop(0)
            else:
                if fullest['qty'] == fullest['cap']:
                    partials.pop(-1)
                else:
                    break

    return moves
