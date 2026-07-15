# Step 8: Move piles of cards from stackable slots to stackable slots.

import random
from dataclasses import dataclass, field
from typing import Optional

import flet as ft

# Constants for layout and styling
BG_COLOR = "#FDEFF4"
SURFACE_COLOR = "#FFF9FC"
PANEL_COLOR = "#FFFFFF"
ACCENT_COLOR = "#F4A7BF"
ACCENT_COLOR_2 = "#BFE8D5"
TEXT_COLOR = "#4C3A44"
TURN_PLAYER = "player"
TURN_AUTO = "auto"

# Card aspect ratio (height / width)
CARD_ASPECT = 100 / 70
COLS = 7
# gap as a fraction of card width - used for sides, top, and between cards
GAP_FACTOR = 0.15


# ---------- Model ----------
@dataclass
class Suite:
    name: str
    color: str


@dataclass
class Rank:
    name: str
    value: int


suites = [
    Suite("hearts", "RED"),
    Suite("diamonds", "RED"),
    Suite("clubs", "BLACK"),
    Suite("spades", "BLACK"),
]

ranks = [
    Rank("Ace", 1),
    Rank("2", 2),
    Rank("3", 3),
    Rank("4", 4),
    Rank("5", 5),
    Rank("6", 6),
    Rank("7", 7),
    Rank("8", 8),
    Rank("9", 9),
    Rank("10", 10),
    Rank("Jack", 11),
    Rank("Queen", 12),
    Rank("King", 13),
]


@ft.observable
@dataclass
class Slot:
    id: str
    col: int  # column index (0..6)
    row: int  # row index (0=top, 1=bottom)
    top: float = 0
    left: float = 0
    cards: list["Card"] = field(default_factory=list)
    stacking: bool = False  # whether cards in this slot stack with offset


@ft.observable
@dataclass
class Card:
    id: str
    suite: Suite
    rank: Rank
    face_up: bool = False
    top: float = 0
    left: float = 0
    home: Optional[Slot] = None  # reference to a Slot, not a string


@ft.observable
@dataclass
class Game:
    card_w: float = 70
    card_h: float = 100
    offset_y: float = 15
    snap_threshold: float = 25
    turn: str = TURN_PLAYER
    cards: list[Card] = field(
        default_factory=lambda: [
            Card(id=f"{suite.name}_{rank.name}", suite=suite, rank=rank)
            for suite in suites
            for rank in ranks
        ]
    )
    slots: list[Slot] = field(
        default_factory=lambda: [
            Slot(id="deck", col=0, row=0),
            Slot(id="waste", col=1, row=0),
            Slot(id="foundation1", col=3, row=0),
            Slot(id="foundation2", col=4, row=0),
            Slot(id="foundation3", col=5, row=0),
            Slot(id="foundation4", col=6, row=0),
            Slot(id="tableau1", col=0, row=1, stacking=True),
            Slot(id="tableau2", col=1, row=1, stacking=True),
            Slot(id="tableau3", col=2, row=1, stacking=True),
            Slot(id="tableau4", col=3, row=1, stacking=True),
            Slot(id="tableau5", col=4, row=1, stacking=True),
            Slot(id="tableau6", col=5, row=1, stacking=True),
            Slot(id="tableau7", col=6, row=1, stacking=True),
        ],
    )

    def __post_init__(self):
        """Initialize homes and coordinates: place cards in the deck slot."""
        random.shuffle(self.cards)

        # Deal cards into tableau1..tableau7
        n = 6
        i = 0
        for card in self.cards:
            self.place_card_in_slot(card, self.slots[n])
            n = n + 1 if n < 12 else 6 + i
            if n >= 12:
                if i < 7:
                    i = i + 1
                else:
                    break

        # Place remaining cards in the deck
        for c in self.cards[self.cards.index(card) + 1 :]:
            self.place_card_in_slot(c, self.slots[0])

        # Turn last card in each tableau face up
        for slot in self.slots[6:]:
            slot.cards[-1].face_up = True

    def layout(self, width: float):
        """Recompute slot positions and card sizes for the given board width."""
        if width <= 0:
            return
        # width = card_w * COLS + gap * (COLS + 1), where gap = card_w * GAP_FACTOR
        factor = COLS + GAP_FACTOR * (COLS + 1)
        self.card_w = width / factor
        self.card_h = self.card_w * CARD_ASPECT
        gap = self.card_w * GAP_FACTOR
        self.offset_y = self.card_h * 0.18
        self.snap_threshold = self.card_w * 0.4

        col_step = self.card_w + gap
        # Equal gap on top, between rows, and sides
        row_y = [gap, gap + self.card_h + gap]

        for s in self.slots:
            s.left = gap + s.col * col_step
            s.top = row_y[s.row]

        # Snap each card back to its home slot's new coordinates
        for slot in self.slots:
            for i, c in enumerate(slot.cards):
                c.left = slot.left
                c.top = slot.top + (self.offset_y * i if slot.stacking else 0)

    def move_to_top(self, cards: list[Card]):
        for card in cards:
            self.cards.remove(card)
            self.cards.append(card)

    def nearest_slot(self, card: Card) -> Optional[Slot]:
        """Return the nearest slot to the card within snap_threshold, or None."""
        for s in self.slots:
            if s != card.home:
                offset = (
                    (len(s.cards) - 1) * self.offset_y
                    if s.stacking and len(s.cards) > 0
                    else 0
                )
                near_x = abs(card.left - s.left) < self.snap_threshold
                near_y = abs(card.top - (s.top + offset)) < self.snap_threshold
                if near_x and near_y:
                    return s
        return None

    def point_in_card_stack(self, x: float, y: float) -> Optional[list[Card]]:
        # Check topmost first so you can grab the card on top
        for c in reversed(self.cards):
            if (c.left <= x <= c.left + self.card_w) and (
                c.top <= y <= c.top + self.card_h
            ):
                return [c] + c.home.cards[c.home.cards.index(c) + 1 :]
        return None

    def place_card_in_slot(self, card: Card, slot: Slot):
        """Place a card in a slot, updating its home and position."""
        previous_slot = card.home
        if card.home is not None:
            card.home.cards.remove(card)
        card.home = slot
        slot.cards.append(card)
        card.left = slot.left
        card.top = (
            slot.top + self.offset_y * (len(slot.cards) - 1)
            if slot.stacking
            else slot.top
        )
        if (
            previous_slot is not None
            and previous_slot.stacking
            and len(previous_slot.cards) > 0
            and not previous_slot.cards[-1].face_up
        ):
            previous_slot.cards[-1].face_up = True
        if self.check_win():
            ft.context.page.show_dialog(
                ft.AlertDialog(
                    title=ft.Text("You won!"),
                    actions=[
                        ft.TextButton(
                            "OK", on_click=lambda e: ft.context.page.pop_dialog()
                        )
                    ],
                )
            )
        return True

    def open_card(self, card: Card):
        # Only flip/move if: face-down, in deck, and it's the top card of the deck
        if not card.face_up and card.home.cards[-1] == card:
            card.face_up = True
            self.move_to_top([card])
            if card.home.id == "deck":
                self.place_card_in_slot(card, self.slots[1])
            return True
        return False

    def reset_deck(self, slot: Slot):
        # Move all cards from waste back to deck in reversed order, face down.
        if slot.id != "deck":
            return False

        if len(slot.cards) > 0:
            return False

        while len(self.slots[1].cards) > 0:
            card = self.slots[1].cards[-1]
            card.face_up = False
            self.move_to_top([card])
            self.place_card_in_slot(card, self.slots[0])

        print("Current cards in deck:", len(self.slots[0].cards))
        return True

    def rules_allow_move(self, cards: list[Card], slot: Slot) -> bool:
        """Basic Solitaire rules for moving cards between slots."""
        if slot.id.startswith("foundation"):
            if len(cards) != 1:
                return False
            if len(slot.cards) == 0 and cards[0].rank.value == 1:
                return True
            if len(slot.cards) > 0:
                top_card = slot.cards[-1]
                if (
                    cards[0].suite == top_card.suite
                    and cards[0].rank.value == top_card.rank.value + 1
                ):
                    return True
            return False
        elif slot.id.startswith("tableau"):
            if len(slot.cards) == 0:
                return cards[0].rank.value == 13
            else:
                top_card = slot.cards[-1]
                if (
                    cards[0].suite.color != top_card.suite.color
                    and cards[0].rank.value == top_card.rank.value - 1
                ):
                    return True
            return False
        else:
            return False

    def try_auto_move(self) -> bool:
        """Perform one automatic action and return True if anything changed."""
        source_slots = [self.slots[1]] + self.slots[6:]

        # Prefer moving to foundations.
        for src in source_slots:
            if len(src.cards) == 0:
                continue
            card = src.cards[-1]
            if not card.face_up:
                continue
            for dst in self.slots[2:6]:
                if self.rules_allow_move([card], dst):
                    self.place_card_in_slot(card, dst)
                    return True

        # Then try tableau moves.
        for src in source_slots:
            if len(src.cards) == 0:
                continue
            card = src.cards[-1]
            if not card.face_up:
                continue
            for dst in self.slots[6:]:
                if dst == src:
                    continue
                if self.rules_allow_move([card], dst):
                    self.place_card_in_slot(card, dst)
                    return True

        # Draw from the deck, or recycle the waste if the deck is empty.
        if len(self.slots[0].cards) > 0:
            return self.open_card(self.slots[0].cards[-1])
        if len(self.slots[0].cards) == 0 and len(self.slots[1].cards) > 0:
            return self.reset_deck(self.slots[0])

        return False

    def check_win(self):
        # Win if all 4 foundation slots have 13 cards each
        return all(len(slot.cards) == 13 for slot in self.slots[2:6])


# ---------- View (pure) ----------
@ft.component
def CardView(
    card: Card, card_w: float, card_h: float, on_card_click, key=None
) -> ft.Control:
    return ft.Container(
        left=card.left,
        top=card.top,
        width=card_w,
        height=card_h,
        border_radius=18,
        border=ft.Border.all(2, ft.Colors.WHITE),
        bgcolor=PANEL_COLOR if card.face_up else ACCENT_COLOR_2,
        alignment=ft.alignment.center,
        padding=4,
        content=(
            ft.Image(src=f"/images/{card.rank.name}_{card.suite.name}.svg")
            if card.face_up
            else ft.Image(src="/images/card_back.png")
        ),
        on_click=lambda _e: on_card_click(card),
    )


@ft.component
def SlotView(
    slot: Slot, card_w: float, card_h: float, on_slot_click, key=None
) -> ft.Control:
    fill = "#FFF5F8" if slot.stacking else "#FFFDFE"
    if slot.id.startswith("foundation"):
        fill = "#FFF0F5"
    elif slot.id == "deck":
        fill = "#F8FFF9"
    elif slot.id == "waste":
        fill = "#FFF8ED"
    return ft.Container(
        left=slot.left,
        top=slot.top,
        width=card_w,
        height=card_h,
        bgcolor=fill,
        border=ft.Border.all(2, ACCENT_COLOR),
        border_radius=18,
        alignment=ft.alignment.center,
        on_click=lambda _e: on_slot_click(slot),
    )


# ---------- App ----------
@ft.component
def App():
    page = ft.context.page
    page.title = "もふもふソリティア"
    page.padding = 0
    page.bgcolor = BG_COLOR

    game, set_game = ft.use_state(lambda: Game())
    board_w, set_board_w = ft.use_state(0.0)
    dragging, set_dragging = ft.use_state(None)  # None or list[Card] being dragged
    start_x, set_start_x = ft.use_state(None)  # initial x of the card being dragged
    start_y, set_start_y = ft.use_state(None)  # initial y of the card being dragged
    auto_busy, set_auto_busy = ft.use_state(False)

    ft.use_effect(lambda: game.layout(board_w), [game, board_w])

    def is_player_turn() -> bool:
        return game.turn == TURN_PLAYER

    def run_auto_turn():
        if game.turn != TURN_AUTO or auto_busy:
            return
        set_auto_busy(True)
        game.try_auto_move()
        game.turn = TURN_PLAYER
        game.notify()
        set_auto_busy(False)

    ft.use_effect(run_auto_turn, [game.turn, auto_busy])

    def on_pan_start(e: ft.DragStartEvent):
        if not is_player_turn():
            set_dragging(None)
            return
        grabbed = game.point_in_card_stack(e.local_position.x, e.local_position.y)
        set_dragging(grabbed)
        if grabbed is not None and grabbed[0].face_up:
            game.move_to_top(grabbed)
            set_start_x(grabbed[0].left)
            set_start_y(grabbed[0].top)

    def on_pan_update(e: ft.DragUpdateEvent):
        if not is_player_turn():
            return
        if dragging is None or not dragging[0].face_up:
            return
        for c in dragging:
            c.left = max(0, c.left + e.local_delta.x)
            c.top = max(0, c.top + e.local_delta.y)
        game.notify()

    def on_pan_end(_: ft.DragEndEvent):
        if not is_player_turn():
            return
        if dragging is None or not dragging[0].face_up:
            return

        s = game.nearest_slot(dragging[0])

        if s is not None and game.rules_allow_move(dragging, s):
            for c in dragging:
                game.place_card_in_slot(c, s)
            game.turn = TURN_AUTO
        else:
            for i, c in enumerate(dragging):
                c.left, c.top = start_x, start_y + i * game.offset_y

        game.notify()
        set_dragging(None)

    def open_card_and_notify(card: Card):
        if not is_player_turn():
            return
        if game.open_card(card):
            game.turn = TURN_AUTO
        game.notify()

    def reset_deck_and_notify(slot: Slot):
        if not is_player_turn():
            return
        if game.reset_deck(slot):
            game.turn = TURN_AUTO
        game.notify()

    def start_new_game(_e):
        set_auto_busy(False)
        set_dragging(None)
        set_start_x(None)
        set_start_y(None)
        set_game(Game())

    cb_reset_deck = ft.use_callback(reset_deck_and_notify, [game])
    cb_open_card = ft.use_callback(open_card_and_notify, [game])

    memo_slot_view = ft.memo(SlotView)
    memo_card_view = ft.memo(CardView)

    board = ft.GestureDetector(
        on_pan_start=on_pan_start,
        on_pan_update=on_pan_update,
        on_pan_end=on_pan_end,
        drag_interval=5,
        on_size_change=lambda e: set_board_w(e.width),
        content=ft.Stack(
            expand=True,
            controls=[ft.Container(expand=True, bgcolor=SURFACE_COLOR, key="bg")]
            + [
                memo_slot_view(s, game.card_w, game.card_h, cb_reset_deck, key=s.id)
                for s in game.slots
            ]
            + [
                memo_card_view(c, game.card_w, game.card_h, cb_open_card, key=c.id)
                for c in game.cards
            ],
        ),
    )

    turn_text = "あなたの番" if game.turn == TURN_PLAYER else "自動で動かす番"
    turn_hint = (
        "カードを動かすと、次は自動で1手進みます。"
        if game.turn == TURN_PLAYER
        else "いまは自動ターン。1回だけ動かして、すぐ戻します。"
    )

    header = ft.Container(
        left=16,
        top=16,
        right=16,
        padding=16,
        border_radius=28,
        bgcolor=PANEL_COLOR,
        border=ft.Border.all(2, "#F6D4E0"),
        content=ft.Column(
            tight=True,
            spacing=6,
            controls=[
                ft.Text(
                    "もふもふソリティア",
                    size=28,
                    weight=ft.FontWeight.BOLD,
                    color=TEXT_COLOR,
                ),
                ft.Text(
                    turn_hint,
                    size=14,
                    color=TEXT_COLOR,
                ),
            ],
        ),
    )

    turn_badge = ft.Container(
        padding=ft.padding.symmetric(horizontal=14, vertical=8),
        border_radius=999,
        bgcolor=ACCENT_COLOR if game.turn == TURN_PLAYER else ACCENT_COLOR_2,
        content=ft.Text(
            turn_text,
            color=TEXT_COLOR,
            weight=ft.FontWeight.BOLD,
        ),
    )

    stats_row = ft.Row(
        wrap=True,
        spacing=10,
        alignment=ft.MainAxisAlignment.START,
        controls=[
            turn_badge,
            ft.Container(
                padding=ft.padding.symmetric(horizontal=14, vertical=8),
                border_radius=999,
                bgcolor="#FFF2F6",
                content=ft.Text(
                    f"Deck {len(game.slots[0].cards)}",
                    color=TEXT_COLOR,
                    weight=ft.FontWeight.BOLD,
                ),
            ),
            ft.Container(
                padding=ft.padding.symmetric(horizontal=14, vertical=8),
                border_radius=999,
                bgcolor="#FFF7EA",
                content=ft.Text(
                    f"Waste {len(game.slots[1].cards)}",
                    color=TEXT_COLOR,
                    weight=ft.FontWeight.BOLD,
                ),
            ),
        ],
    )

    bottom_bar = ft.Container(
        left=16,
        right=16,
        bottom=16,
        padding=14,
        border_radius=28,
        bgcolor=PANEL_COLOR,
        border=ft.Border.all(2, "#F6D4E0"),
        content=ft.Row(
            wrap=True,
            spacing=12,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.FilledButton("New Game", on_click=start_new_game),
                stats_row,
            ],
        ),
    )

    board_shell = ft.Container(
        left=16,
        right=16,
        top=110,
        bottom=96,
        padding=10,
        border_radius=32,
        bgcolor=SURFACE_COLOR,
        border=ft.Border.all(2, "#F6D4E0"),
        content=board,
    )

    return ft.Stack(
        expand=True,
        controls=[
            ft.Container(expand=True, bgcolor=BG_COLOR),
            ft.Container(
                left=-50,
                top=-30,
                width=180,
                height=180,
                border_radius=90,
                bgcolor="#FFD5E5",
                opacity=0.55,
            ),
            ft.Container(
                right=-40,
                top=80,
                width=200,
                height=200,
                border_radius=100,
                bgcolor="#D9F3E8",
                opacity=0.45,
            ),
            ft.Container(
                left=40,
                bottom=60,
                width=110,
                height=110,
                border_radius=55,
                bgcolor="#FFF1C8",
                opacity=0.35,
            ),
            header,
            board_shell,
            bottom_bar,
        ],
    )


if __name__ == "__main__":
    ft.run(lambda page: page.render(App))
