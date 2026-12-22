# bash completion for back2src

_back2src()
{
	local cur prev words cword
	_init_completion || return

	if [[ $cur == -* ]]; then
		COMPREPLY=($(compgen -W '-n --dry-run -r --recursive --rooted --hardlinks -s --pin-size --ignore-broken -i --interactive -v --verbose -q --quiet -h --help -V --version' -- "$cur"))
		return
	fi

	_filedir -d
}

complete -F _back2src back2src
