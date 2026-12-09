import numpy as np
import pytest

import global_parm
import MFLD
import MHDR


class FakeFSL:
    def __init__(self, ID, x, y, z, burner, regions=()):
        self.ID, self.FIRE_BURNER_SIZE = ID, burner
        self.SAMPLES = [np.array(x, dtype=float), np.array(y, dtype=float), np.array(z, dtype=float)]
        self.REGION_SAMPLES = np.array(regions)
        self.PRODUCT, self.REGION_WEIGHTS, self.RANDOM_SEEDS = False, [1.0], []


class FakeGenerator:
    # X and Y uniform over 0-room_x / 0-room_y (rounded to 0.1), Z constant 0
    def __init__(self, fire, room_x, room_y):
        keys = ['X', 'Y', 'Z']
        self.SAMPLES = dict(zip(keys, fire.SAMPLES))
        self.DISTRIBUTION_TYPE = {'X': 'UNIFORM', 'Y': 'UNIFORM', 'Z': 'CONSTANT'}
        self.CONSTANT = {'X': None, 'Y': None, 'Z': 0.0}
        self.MINIMUM = {'X': 0.0, 'Y': 0.0, 'Z': None}
        self.MAXIMUM = {'X': room_x, 'Y': room_y, 'Z': None}
        self.PEAK = self.MEAN = self.STDEV = self.INCREASE = self.LOGICAL_VALUE = dict.fromkeys(keys)
        self.VALUE_TYPE = dict.fromkeys(keys, 'APPROX')
        self.APPROX_VALUE = dict.fromkeys(keys, 0.1)


@pytest.fixture
def seeds(capsys):
    global_parm._INIT()
    MHDR.DEFINE_SEEDS(1)


def burner_boxes(fire, case):
    low = [fire.SAMPLES[k][case] for k in range(3)]
    return [low[0], low[0] + fire.FIRE_BURNER_SIZE[0], low[1], low[1] + fire.FIRE_BURNER_SIZE[1], low[2], low[2] + fire.FIRE_BURNER_SIZE[2]]


def box_overlap(a, b):
    return all(a[2 * k] < b[2 * k + 1] - 1e-9 and b[2 * k] < a[2 * k + 1] - 1e-9 for k in range(3))


def overlaps(a, b, case):
    return all(a.SAMPLES[k][case] < b.SAMPLES[k][case] + b.FIRE_BURNER_SIZE[k] and
               b.SAMPLES[k][case] < a.SAMPLES[k][case] + a.FIRE_BURNER_SIZE[k] for k in range(3))


def test_overlapping_case_is_fixed_by_swapping_positions():
    a = FakeFSL('A', [0, 0, 20], [0, 0, 0], [0, 0, 0], [1, 1, 0.2])
    b = FakeFSL('B', [0.5, 5, 9], [0, 0, 0], [0, 0, 0], [1, 1, 0.2], regions=[1, 2, 3])
    MFLD.SEPARATE_FIRE_SOURCES([a, b], 3)
    assert not any(overlaps(a, b, case) for case in range(3))
    # B keeps exactly its sampled positions, only their case order changes, and regions move with them
    assert sorted(b.SAMPLES[0]) == [0.5, 5, 9]
    assert dict(zip(b.SAMPLES[0], b.REGION_SAMPLES)) == {0.5: 1, 5: 2, 9: 3}
    assert list(a.SAMPLES[0]) == [0, 0, 20]


def test_chain_of_moves_when_no_single_swap_works():
    # B's position 0.5 only fits in case 2, whose position 5 only fits in case 1, whose position 9 fits in case 0
    a = FakeFSL('A', [5, 9, 0], [0, 0, 0], [0, 0, 0], [1, 1, 0.2])
    b = FakeFSL('B', [0.5, 5, 9], [0, 0, 0], [0, 0, 0], [1, 1, 0.2])
    MFLD.SEPARATE_FIRE_SOURCES([a, b], 3)
    assert not any(overlaps(a, b, case) for case in range(3))
    assert sorted(b.SAMPLES[0]) == [0.5, 5, 9]


def test_cases_without_overlap_are_not_changed():
    a = FakeFSL('A', [0, 0, 20], [0, 0, 0], [0, 0, 0], [1, 1, 0.2])
    b = FakeFSL('B', [0.5, 5, 9], [0, 0, 0], [0, 0, 0], [1, 1, 0.2])
    MFLD.SEPARATE_FIRE_SOURCES([a, b], 3)
    assert b.SAMPLES[0][1] == 5


def test_burners_that_only_touch_are_left_alone():
    a = FakeFSL('A', [0, 0], [0, 0], [0, 0], [1, 1, 0.2])
    b = FakeFSL('B', [1, 2], [0, 0], [0, 0], [1, 1, 0.2])
    MFLD.SEPARATE_FIRE_SOURCES([a, b], 2)
    assert list(b.SAMPLES[0]) == [1, 2]


def test_fires_on_different_floors_do_not_overlap():
    a = FakeFSL('A', [0], [0], [0], [1, 1, 0.2])
    b = FakeFSL('B', [0], [0], [4], [1, 1, 0.2])
    MFLD.SEPARATE_FIRE_SOURCES([a, b], 1)
    assert list(b.SAMPLES[2]) == [4]


def test_error_when_no_swap_can_separate_the_fires():
    a = FakeFSL('A', [0, 0], [0, 0], [0, 0], [1, 1, 0.2])
    b = FakeFSL('B', [0.5, 0.2], [0, 0], [0, 0], [1, 1, 0.2])
    with pytest.raises(ValueError, match="'B' overlaps"):
        MFLD.SEPARATE_FIRE_SOURCES([a, b], 2)


def test_burner_area_is_taken_from_the_fire():
    fire = FakeFSL('fire A', [0], [0], [0], [1.5, 0.6, 0.2])
    assert MFLD.BURNER_AREA_FROM_FSL('CURVE', 'fire A', [fire]) == pytest.approx(0.9)
    assert MFLD.BURNER_AREA_FROM_FSL('CURVE', ['fire A'], [fire], FIRE_BURNER_AREA=0.9) == pytest.approx(0.9)


def test_burner_area_that_does_not_match_the_fire_is_an_error():
    fire = FakeFSL('fire A', [0], [0], [0], [1.5, 0.6, 0.2])
    with pytest.raises(ValueError, match='does not match'):
        MFLD.BURNER_AREA_FROM_FSL('CURVE', 'fire A', [fire], FIRE_BURNER_AREA=1)


def test_burner_area_from_unknown_fire_is_an_error():
    with pytest.raises(ValueError, match='no matching &GFSL'):
        MFLD.BURNER_AREA_FROM_FSL('CURVE', 'fire X', [FakeFSL('fire A', [0], [0], [0], [1, 1, 0.2])])


def test_fixed_obstacles_skip_moved_lines_and_mult_id(capsys):
    lines = [('OBST', {'ID': 'table', 'XB': [5, 3, 2, 3, 0, 0.75]}),
             ('OBST', {'ID': 'fire A', 'XB': [0, 1, 0, 1, 0, 0.2]}),
             ('OBST', {'ID': 'shelf', 'XB': [0, 1, 0, 1, 0, 1], 'MULT_ID': 'row'}),
             ('VENT', {'ID': 'v', 'XB': [0, 1, 0, 1, 0, 0]})]
    obstacles = MFLD.COLLECT_FIXED_OBSTACLES(lines, {'fire A'})
    assert obstacles.tolist() == [[3, 5, 2, 3, 0, 0.75]]
    assert '1 &OBST line(s)' in capsys.readouterr().out


def test_burner_touching_an_obstacle_does_not_overlap():
    table = np.array([[3, 5, 2, 3, 0, 0.75]], dtype=float)
    positions = [[2, 2, 0], [2.5, 2, 0], [3, 3, 0.75]]   # touches the side, overlaps, stands on top
    assert MFLD.OVERLAPS_BOXES(positions, [1, 1, 0.2], table).tolist() == [False, True, False]


def test_positions_on_a_fixed_obstacle_are_drawn_again(seeds):
    fire = FakeFSL('A', [3.5, 0.0, 6.0], [2.0, 0.0, 3.0], [0, 0, 0], [1, 1, 0.2])
    generator = FakeGenerator(fire, 7.0, 4.0)
    table = np.array([[3, 5, 2, 3, 0, 0.75]], dtype=float)
    assert MFLD.AVOID_FIXED_OBSTACLES(fire, generator, table, 3) == 1
    assert [fire.SAMPLES[k][1] for k in range(3)] == [0.0, 0.0, 0]   # clear positions are kept
    assert not box_overlap(burner_boxes(fire, 0), table[0])
    assert 0 <= fire.SAMPLES[0][0] <= 7 and fire.SAMPLES[2][0] == 0
    assert len(fire.RANDOM_SEEDS) == 1                                # the redraw seed is recorded
    assert generator.SAMPLES['X'] is fire.SAMPLES[0]


def test_random_obstruction_is_avoided_by_moving_cases():
    # the cabinet only exists at x 0-1 in case 0 and at x 5-6 in case 1
    a = FakeFSL('A', [0.5, 5.5], [0, 0], [0, 0], [1, 1, 0.2])
    cabinet = np.array([[0, 1, 0, 1, 0, 2], [5, 6, 0, 1, 0, 2]], dtype=float)
    MFLD.SEPARATE_FIRE_SOURCES([a], 2, CASE_OBSTACLES=[cabinet])
    assert list(a.SAMPLES[0]) == [5.5, 0.5]


def test_position_blocked_in_every_case_is_drawn_again(seeds):
    # A sits at x 0-1 in both cases, so B's position x=0.5 fits no case and must be drawn again
    a = FakeFSL('A', [0, 0], [0, 0], [0, 0], [1, 1, 0.2])
    b = FakeFSL('B', [0.5, 3], [0, 0], [0, 0], [1, 1, 0.2])
    MFLD.SEPARATE_FIRE_SOURCES([a, b], 2, SAMPLE_GENERATORS=[FakeGenerator(a, 6, 4), FakeGenerator(b, 6, 4)])
    assert not any(box_overlap(burner_boxes(a, case), burner_boxes(b, case)) for case in range(2))
    assert 3 in list(b.SAMPLES[0])

