// A second program for the 4×4 answer: plain minimax with no pruning and no table, written
// without looking at the Rattle program's layout (columns of bits here, one byte a cell there).
// It proves nothing: it is a test. Run it with: rustc -O small/reference/minimax.rs -o /tmp/minimax && /tmp/minimax
const W: usize = 4;
const H: usize = 4;

fn won(mask: u32) -> bool {
    // bit c * (H + 1) + r; the spare row stops lines from wrapping between columns
    for shift in [1, H + 1, H, H + 2] {
        let pairs = mask & (mask >> shift);
        if pairs & (pairs >> (2 * shift)) != 0 {
            return true;
        }
    }
    false
}

// The result for the player to move: -1 a loss, 0 a draw, 1 a win.
fn solve(mine: u32, theirs: u32, heights: &mut [usize; W], left: usize, nodes: &mut u64) -> i32 {
    *nodes += 1;
    if won(theirs) {
        return -1;
    }
    if left == 0 {
        return 0;
    }
    let mut best = -1;
    for c in 0..W {
        if heights[c] < H {
            let bit = 1u32 << (c * (H + 1) + heights[c]);
            heights[c] += 1;
            let value = -solve(theirs, mine | bit, heights, left - 1, nodes);
            heights[c] -= 1;
            if value > best {
                best = value;
            }
        }
    }
    best
}

fn main() {
    let mut nodes = 0;
    let value = solve(0, 0, &mut [0; W], W * H, &mut nodes);
    println!("board {W}x{H}: result for the first player {value} (-1 loss, 0 draw, 1 win), {nodes} positions visited");
    std::process::exit(value + 1);
}
