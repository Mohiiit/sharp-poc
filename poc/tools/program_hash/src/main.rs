use std::env;
use std::error::Error;
use std::path::PathBuf;

use cairo_program_runner_lib::hints::program_hash::compute_program_hash_chain;
use cairo_program_runner_lib::hints::types::HashFunc;
use cairo_program_runner_lib::tasks::create_cairo0_program_task;

fn print_usage() {
    eprintln!(
        "Usage: program_hash --program <path> [--hash pedersen|poseidon|blake] [--bootloader-version <n>]"
    );
}

fn parse_hash(arg: &str) -> Result<HashFunc, String> {
    HashFunc::try_from(arg.to_string())
}

fn main() -> Result<(), Box<dyn Error>> {
    let mut args = env::args().skip(1);
    let mut program_path: Option<PathBuf> = None;
    let mut hash_func = HashFunc::Pedersen;
    let mut bootloader_version: usize = 0;

    while let Some(arg) = args.next() {
        match arg.as_str() {
            "--program" => {
                let value = args.next().ok_or("--program requires a value")?;
                program_path = Some(PathBuf::from(value));
            }
            "--hash" => {
                let value = args.next().ok_or("--hash requires a value")?;
                hash_func = parse_hash(&value).map_err(|e| format!("{e}"))?;
            }
            "--bootloader-version" => {
                let value = args.next().ok_or("--bootloader-version requires a value")?;
                bootloader_version = value.parse()?;
            }
            "-h" | "--help" => {
                print_usage();
                return Ok(());
            }
            other => {
                return Err(format!("Unknown argument: {other}").into());
            }
        }
    }

    let program_path = program_path.ok_or("--program is required")?;
    let task = create_cairo0_program_task(&program_path, None)?;
    let stripped = task.get_program()?;
    let hash = compute_program_hash_chain(&stripped, bootloader_version, hash_func)?;

    println!("{:#x}", hash);
    Ok(())
}
