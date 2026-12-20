target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128"
target triple = "arm64-apple-macosx27.2.0"

%Unit = type i1
%Bool = type i1
%Byte = type i8
%Word8 = type i8
%Word16 = type i16
%Word32 = type i32
%Word64 = type i64
%Word128 = type i128
%Char8 = type i8
%Char16 = type i16
%Char32 = type i32
%Int8 = type i8
%Int16 = type i16
%Int32 = type i32
%Int64 = type i64
%Int128 = type i128
%Nat8 = type i8
%Nat16 = type i16
%Nat32 = type i32
%Nat64 = type i64
%Nat128 = type i128
%Float16 = type half
%Float32 = type float
%Float64 = type double
%Fixed32 = type i32
%Fixed64 = type i64
%Size = type i64
%Str8 = type [0 x %Char8]
%Str16 = type [0 x %Char16]
%Str32 = type [0 x %Char32]
%__VA_List = type ptr

declare void @llvm.memcpy.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memmove.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memset.p0.i32(ptr, i8, i32, i1)
declare ptr @llvm.stacksave()
declare void @llvm.stackrestore(ptr)

; MODULE: client

; -- print includes --
; from included ctypes64
%Str = type %Str8
%Char = type %Char8
%ConstChar = type %Char
%SignedChar = type %Int8
%UnsignedChar = type %Nat8
%Short = type %Int16
%UnsignedShort = type %Nat16
%Int = type %Int32
%UnsignedInt = type %Nat32
%LongInt = type %Int64
%UnsignedLongInt = type %Nat64
%Long = type %Int64
%UnsignedLong = type %Nat64
%LongLong = type %Int64
%UnsignedLongLong = type %Nat64
%LongLongInt = type %Int64
%UnsignedLongLongInt = type %Nat64
%Float = type %Float32
%Double = type %Float64
%LongDouble = type %Float64
%SizeT = type %UnsignedLongInt
%SSizeT = type %LongInt
%IntPtrT = type %Nat64
%PtrDiffT = type %Int64
%OffT = type %Int64
%USecondsT = type %Nat32
%PIDT = type %Int32
%UIDT = type %Nat32
%GIDT = type %Nat32
; from included stdio
%FILE = type opaque
%FposT = type %Nat8
%CharStr = type %Str
%ConstCharStr = type %CharStr
declare %Int @fclose(ptr %f)
declare %Int @feof(ptr %f)
declare %Int @ferror(ptr %f)
declare %Int @fflush(ptr %f)
declare %Int @fgetpos(ptr %f, ptr %pos)
declare ptr @fopen(ptr %fname, ptr %mode)
declare %SizeT @fread(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare %SizeT @fwrite(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare ptr @freopen(ptr %fname, ptr %mode, ptr %f)
declare %Int @fseek(ptr %f, %LongInt %offset, %Int %whence)
declare %Int @fsetpos(ptr %f, ptr %pos)
declare %LongInt @ftell(ptr %f)
declare %Int @remove(ptr %fname)
declare %Int @rename(ptr %old_filename, ptr %new_filename)
declare void @rewind(ptr %f)
declare void @setbuf(ptr %f, ptr %buf)
declare %Int @setvbuf(ptr %f, ptr %buf, %Int %mode, %SizeT %size)
declare ptr @tmpfile()
declare ptr @tmpnam(ptr %str)
declare %Int @printf(ptr %str, ...)
declare %Int @scanf(ptr %str, ...)
declare %Int @fprintf(ptr %f, ptr %format, ...)
declare %Int @fscanf(ptr %f, ptr %format, ...)
declare %Int @sscanf(ptr %buf, ptr %format, ...)
declare %Int @sprintf(ptr %buf, ptr %format, ...)
declare %Int @snprintf(ptr %buf, %SizeT %size, ptr %format, ...)
declare %Int @vfprintf(ptr %f, ptr %format, %__VA_List %args)
declare %Int @vprintf(ptr %format, %__VA_List %args)
declare %Int @vsprintf(ptr %str, ptr %format, %__VA_List %args)
declare %Int @vsnprintf(ptr %str, %SizeT %n, ptr %format, %__VA_List %args)
declare %Int @__vsnprintf_chk(ptr %dest, %SizeT %len, %Int %flags, %SizeT %dstlen, ptr %format, %__VA_List %arg)
declare %Int @fgetc(ptr %f)
declare %Int @fputc(%Int %char, ptr %f)
declare ptr @fgets(ptr %str, %Int %n, ptr %f)
declare %Int @fputs(ptr %str, ptr %f)
declare %Int @getc(ptr %f)
declare %Int @getchar()
declare %Int @putc(%Int %char, ptr %f)
declare %Int @putchar(%Int %char)
declare %Int @puts(ptr %str)
declare %Int @ungetc(%Int %char, ptr %f)
declare void @perror(ptr %str)
; from included stdlib
declare void @abort()
declare %Int @abs(%Int %x)
declare %Int @atexit(ptr %x)
declare %Double @atof(ptr %nptr)
declare %Int @atoi(ptr %nptr)
declare %LongInt @atol(ptr %nptr)
declare ptr @calloc(%SizeT %num, %SizeT %size)
declare void @exit(%Int %x)
declare void @free(ptr %ptr)
declare ptr @getenv(ptr %name)
declare %LongInt @labs(%LongInt %x)
declare ptr @secure_getenv(ptr %name)
declare ptr @malloc(%SizeT %size)
declare %Int @system(ptr %string)
; from included unistd
declare %Int @access(ptr %path, %Int %amode)
declare %UnsignedInt @alarm(%UnsignedInt %seconds)
declare %Int @brk(ptr %end_data_segment)
declare %Int @chdir(ptr %path)
declare %Int @chroot(ptr %path)
declare %Int @chown(ptr %pathname, %UIDT %owner, %GIDT %group)
declare %Int @close(%Int %fildes)
declare %SizeT @confstr(%Int %name, ptr %buf, %SizeT %len)
declare ptr @crypt(ptr %key, ptr %salt)
declare ptr @ctermid(ptr %s)
declare ptr @cuserid(ptr %s)
declare %Int @dup(%Int %fildes)
declare %Int @dup2(%Int %fildes, %Int %fildes2)
declare void @encrypt(ptr %block, %Int %edflag)
declare %Int @execl(ptr %path, ptr %arg0, ...)
declare %Int @execle(ptr %path, ptr %arg0, ...)
declare %Int @execlp(ptr %file, ptr %arg0, ...)
declare %Int @execv(ptr %path, ptr %argv)
declare %Int @execve(ptr %path, ptr %argv, ptr %envp)
declare %Int @execvp(ptr %file, ptr %argv)
declare void @_exit(%Int %status)
declare %Int @fchown(%Int %fildes, %UIDT %owner, %GIDT %group)
declare %Int @fchdir(%Int %fildes)
declare %Int @fdatasync(%Int %fildes)
declare %PIDT @fork()
declare %LongInt @fpathconf(%Int %fildes, %Int %name)
declare %Int @fsync(%Int %fildes)
declare %Int @ftruncate(%Int %fildes, %OffT %length)
declare ptr @getcwd(ptr %buf, %SizeT %size)
declare %Int @getdtablesize()
declare %GIDT @getegid()
declare %UIDT @geteuid()
declare %GIDT @getgid()
declare %Int @getgroups(%Int %gidsetsize, ptr %grouplist)
declare %Long @gethostid()
declare ptr @getlogin()
declare %Int @getlogin_r(ptr %name, %SizeT %namesize)
declare %Int @getopt(%Int %argc, ptr %argv, ptr %optstring)
declare %Int @getpagesize()
declare ptr @getpass(ptr %prompt)
declare %PIDT @getpgid(%PIDT %pid)
declare %PIDT @getpgrp()
declare %PIDT @getpid()
declare %PIDT @getppid()
declare %PIDT @getsid(%PIDT %pid)
declare %UIDT @getuid()
declare ptr @getwd(ptr %path_name)
declare %Int @isatty(%Int %fildes)
declare %Int @lchown(ptr %path, %UIDT %owner, %GIDT %group)
declare %Int @link(ptr %path1, ptr %path2)
declare %Int @lockf(%Int %fildes, %Int %function, %OffT %size)
declare %OffT @lseek(%Int %fildes, %OffT %offset, %Int %whence)
declare %Int @nice(%Int %incr)
declare %LongInt @pathconf(ptr %path, %Int %name)
declare %Int @pause()
declare %Int @pipe(ptr %fildes)
declare %SSizeT @pread(%Int %fildes, ptr %buf, %SizeT %nbyte, %OffT %offset)
declare %SSizeT @pwrite(%Int %fildes, ptr %buf, %SizeT %nbyte, %OffT %offset)
declare %SSizeT @read(%Int %fildes, ptr %buf, %SizeT %nbyte)
declare %Int @readlink(ptr %path, ptr %buf, %SizeT %bufsize)
declare %Int @rmdir(ptr %path)
declare ptr @sbrk(%IntPtrT %incr)
declare %Int @setgid(%GIDT %gid)
declare %Int @setpgid(%PIDT %pid, %PIDT %pgid)
declare %PIDT @setpgrp()
declare %Int @setregid(%GIDT %rgid, %GIDT %egid)
declare %Int @setreuid(%UIDT %ruid, %UIDT %euid)
declare %PIDT @setsid()
declare %Int @setuid(%UIDT %uid)
declare %UnsignedInt @sleep(%UnsignedInt %seconds)
declare void @swab(ptr %src, ptr %dst, %SSizeT %nbytes)
declare %Int @symlink(ptr %path1, ptr %path2)
declare void @sync()
declare %LongInt @sysconf(%Int %name)
declare %PIDT @tcgetpgrp(%Int %fildes)
declare %Int @tcsetpgrp(%Int %fildes, %PIDT %pgid_id)
declare %Int @truncate(ptr %path, %OffT %length)
declare ptr @ttyname(%Int %fildes)
declare %Int @ttyname_r(%Int %fildes, ptr %name, %SizeT %namesize)
declare %USecondsT @ualarm(%USecondsT %useconds, %USecondsT %interval)
declare %Int @unlink(ptr %path)
declare %Int @usleep(%USecondsT %useconds)
declare %PIDT @vfork()
declare %SSizeT @write(%Int %fildes, ptr %buf, %SizeT %nbyte)
; from included socket
%InAddrT = type %Nat32
%InPortT = type %Nat16
%SocklenT = type %Nat32
%SockAddr = type {
	%UnsignedShort,
	[14 x %Char8]
}

%Struct_in_addr = type {
	%InAddrT
}

%SockAddrIn = type {
	%Nat8,
	%Nat8,
	%UnsignedShort,
	%Struct_in_addr,
	[8 x %Nat8]
}

declare %Int @setsockopt(%Int %socket, %Int %level, %Int %option_name, ptr %option_value, %SocklenT %option_len)
%AddressFamily = type %Nat8
declare %InAddrT @inet_addr(ptr %cp)
declare %Int @socket(%AddressFamily zeroext %domain, %Int %_type, %Int %protocol)
declare %Int @bind(%Int %socket, ptr %addr, %SocklenT %addrlen)
declare %Int @listen(%Int %socket, %Int %backlog)
declare %Int @connect(%Int %socket, ptr %addr, %SocklenT %addrlen)
declare %SSizeT @send(%Int %socket, ptr %buf, %SizeT %len, %Int %flags)
declare %SSizeT @recv(%Int %socket, ptr %buf, %SizeT %len, %Int %flags)
declare %Int @accept(%Int %socket, ptr %addr, ptr %addrlen)
; -- end print includes --
; -- print imports 'client' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'client' --
; -- strings --
@.str1 = private constant [20 x i8] [i8 91, i8 45, i8 93, i8 32, i8 69, i8 114, i8 114, i8 111, i8 114, i8 32, i8 105, i8 110, i8 32, i8 115, i8 111, i8 99, i8 107, i8 101, i8 116, i8 0]
@.str2 = private constant [27 x i8] [i8 91, i8 43, i8 93, i8 32, i8 83, i8 101, i8 114, i8 118, i8 101, i8 114, i8 32, i8 115, i8 111, i8 99, i8 107, i8 101, i8 116, i8 32, i8 99, i8 114, i8 101, i8 97, i8 116, i8 101, i8 100, i8 10, i8 0]
@.str3 = private constant [10 x i8] [i8 49, i8 50, i8 55, i8 46, i8 48, i8 46, i8 48, i8 46, i8 49, i8 0]
@.str4 = private constant [24 x i8] [i8 91, i8 45, i8 93, i8 32, i8 69, i8 114, i8 114, i8 111, i8 114, i8 32, i8 105, i8 110, i8 32, i8 67, i8 111, i8 110, i8 110, i8 101, i8 99, i8 116, i8 105, i8 110, i8 103, i8 0]
@.str5 = private constant [25 x i8] [i8 91, i8 43, i8 93, i8 32, i8 67, i8 111, i8 110, i8 110, i8 101, i8 99, i8 116, i8 101, i8 100, i8 32, i8 116, i8 111, i8 32, i8 115, i8 101, i8 114, i8 118, i8 101, i8 114, i8 10, i8 0]
@.str6 = private constant [9 x i8] [i8 102, i8 105, i8 108, i8 101, i8 46, i8 116, i8 120, i8 116, i8 0]
@.str7 = private constant [2 x i8] [i8 114, i8 0]
@.str8 = private constant [26 x i8] [i8 91, i8 45, i8 93, i8 32, i8 69, i8 114, i8 114, i8 111, i8 114, i8 32, i8 105, i8 110, i8 32, i8 114, i8 101, i8 97, i8 100, i8 105, i8 110, i8 103, i8 32, i8 102, i8 105, i8 108, i8 101, i8 0]
@.str9 = private constant [33 x i8] [i8 91, i8 43, i8 93, i8 32, i8 70, i8 105, i8 108, i8 101, i8 32, i8 100, i8 97, i8 116, i8 97, i8 32, i8 115, i8 101, i8 110, i8 100, i8 32, i8 115, i8 117, i8 99, i8 99, i8 101, i8 115, i8 115, i8 102, i8 117, i8 108, i8 108, i8 121, i8 10, i8 0]
@.str10 = private constant [26 x i8] [i8 91, i8 45, i8 93, i8 32, i8 69, i8 114, i8 114, i8 111, i8 114, i8 32, i8 105, i8 110, i8 32, i8 115, i8 101, i8 110, i8 100, i8 117, i8 110, i8 103, i8 32, i8 100, i8 97, i8 116, i8 97, i8 0]
@.str11 = private constant [34 x i8] [i8 91, i8 43, i8 93, i8 32, i8 68, i8 105, i8 115, i8 99, i8 111, i8 110, i8 110, i8 101, i8 99, i8 116, i8 101, i8 100, i8 32, i8 102, i8 114, i8 111, i8 109, i8 32, i8 116, i8 104, i8 101, i8 32, i8 115, i8 101, i8 114, i8 118, i8 101, i8 114, i8 10, i8 0]
; -- endstrings --
define internal zeroext %Bool @sendFile(ptr %fp, %Int %sockFd) {
	%data = alloca [1024 x %Char8], align 1
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %data, i8 0, %Nat32 1024, i1 0)
; while_1
	br label %1
1:
	; again_1
	%2 = call ptr @fgets(ptr %data, %Int 1024, ptr %fp)
	%3 = icmp ne ptr %2, null
	br %Bool %3, label %4, label %10
4:
	; body_1
; if_0
	%5 = call %SSizeT @send(%Int %sockFd, ptr %data, %SizeT 1024, %Int 0)
	%6 = icmp eq %SSizeT %5, -1
	br %Bool %6, label %7, label %9
7:
	; then_0
	ret %Bool 0
8:
	br label %9
9:
	; endif_0
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %data, i8 0, %Nat32 1024, i1 0)
	br label %1
10:
	; break_1
	ret %Bool 1
}

define %Int @main() {
	%server_addr = alloca %SockAddrIn, align 4
	%e = alloca %Int, align 4
	%sockFd = call %Int @socket(%AddressFamily zeroext 2, %Int 1, %Int 0)
; if_0
	%1 = icmp slt %Int %sockFd, 0
	br %Bool %1, label %2, label %3
2:
	; then_0
	call void @perror(ptr @.str1)
	call void @exit(%Int 1)
	br label %3
3:
	; endif_0
	%4 = call %Int (ptr, ...) @printf(ptr @.str2)
	%5 = call %InAddrT @inet_addr(ptr @.str3)
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %server_addr, i8 0, %Nat32 16, i1 0)
	%6 = getelementptr %SockAddrIn, ptr %server_addr, %Int32 0, %Int32 1
	store %AddressFamily 2, ptr %6
	%7 = getelementptr %SockAddrIn, ptr %server_addr, %Int32 0, %Int32 2
	store %UnsignedShort 8080, ptr %7
	%8 = getelementptr %SockAddrIn, ptr %server_addr, %Int32 0, %Int32 3
	%9 = getelementptr %Struct_in_addr, ptr %8, %Int32 0, %Int32 0
	store %InAddrT %5, ptr %9
	%10 = call %Int @connect(%Int %sockFd, ptr %server_addr, %SocklenT 16)
	store %Int %10, ptr %e
; if_1
	%11 = load %Int, ptr %e
	%12 = icmp slt %Int %11, 0
	br %Bool %12, label %13, label %14
13:
	; then_1
	call void @perror(ptr @.str4)
	call void @exit(%Int 1)
	br label %14
14:
	; endif_1
	%15 = call %Int (ptr, ...) @printf(ptr @.str5)
	%fp = call ptr @fopen(ptr @.str6, ptr @.str7)
; if_2
	%16 = icmp eq ptr %fp, null
	br %Bool %16, label %17, label %18
17:
	; then_2
	call void @perror(ptr @.str8)
	call void @exit(%Int 1)
	br label %18
18:
	; endif_2
	%suc = call zeroext %Bool @sendFile(ptr %fp, %Int %sockFd)
; if_3
	br %Bool %suc, label %19, label %21
19:
	; then_3
	%20 = call %Int (ptr, ...) @printf(ptr @.str9)
	br label %22
21:
	; else_3
	call void @perror(ptr @.str10)
	br label %22
22:
	; endif_3
	%23 = call %Int @close(%Int %sockFd)
	%24 = call %Int (ptr, ...) @printf(ptr @.str11)
	ret %Int 0
}
