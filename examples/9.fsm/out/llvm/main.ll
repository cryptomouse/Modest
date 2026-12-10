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

; MODULE: main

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
; -- end print includes --
; -- print imports 'main' --

; from import "builtin"

; end from import "builtin"
; from included assert
declare void @assert(%Bool %cond)

; from import "fsm"
%fsm_StageId = type %Word16
%fsm_ComplexState = type {
	ptr,
	%fsm_StageId
}

%fsm_StateServiceRoutine = type %fsm_ComplexState (%fsm_ComplexState, ptr)
%fsm_StateDesc = type {
	ptr,
	%Nat16,
	ptr
}

%fsm_FSM = type {
	ptr,
	%fsm_ComplexState,
	%fsm_ComplexState,
	ptr,
	%Nat32,
	%Bool
}

declare void @fsm_init(ptr %self, ptr %id, ptr %initState, ptr %payload)
declare void @fsm_task(ptr %self)
declare void @fsm_tick(ptr %self)
declare %fsm_ComplexState @fsm_cmdSwitchState(ptr %self, ptr %state)
declare %fsm_ComplexState @fsm_cmdSwitchStage(ptr %self, %Word16 %stage)
declare %fsm_ComplexState @fsm_cmdNextStage(ptr %self)
declare %fsm_ComplexState @fsm_cmdNextStageLimited(ptr %self, %Nat32 %t)
declare %fsm_ComplexState @fsm_getComplexState(ptr %__fsm)
declare ptr @fsm_getState(ptr %__fsm)
declare %fsm_StageId @fsm_getStage(ptr %__fsm)
declare ptr @fsm_getStateName(ptr %fsm)

; end from import "fsm"
; -- end print imports 'main' --
; -- strings --
@.str1 = private constant [7 x i8] [i8 115, i8 116, i8 97, i8 116, i8 101, i8 48, i8 0]
@.str2 = private constant [7 x i8] [i8 115, i8 116, i8 97, i8 116, i8 101, i8 49, i8 0]
@.str3 = private constant [7 x i8] [i8 115, i8 116, i8 97, i8 116, i8 101, i8 50, i8 0]
@.str4 = private constant [6 x i8] [i8 70, i8 83, i8 77, i8 95, i8 48, i8 0]
; -- endstrings --
@fsm0 = internal global %fsm_FSM zeroinitializer
@state0 = internal global %fsm_StateDesc {
	ptr @.str1,
	%Nat16 4,
	ptr @routine0
}
@state1 = internal global %fsm_StateDesc {
	ptr @.str2,
	%Nat16 4,
	ptr @routine1
}
@state2 = internal global %fsm_StateDesc {
	ptr @.str3,
	%Nat16 4,
	ptr @routine2
}
define internal %fsm_ComplexState @routine0(%fsm_ComplexState %__state, ptr %payload) {
	%state = alloca %fsm_ComplexState
	store %fsm_ComplexState %__state, ptr %state
; if_0
	%1 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%2 = load %fsm_StageId, ptr %1
	%3 = icmp eq %fsm_StageId %2, 0
	br %Bool %3, label %4, label %7
4:
	; then_0
	%5 = call %fsm_ComplexState @fsm_cmdNextStage(ptr @fsm0)
	ret %fsm_ComplexState %5
6:
	br label %29
7:
	; else_0
; if_1
	%8 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%9 = load %fsm_StageId, ptr %8
	%10 = icmp eq %fsm_StageId %9, 1
	br %Bool %10, label %11, label %14
11:
	; then_1
	%12 = call %fsm_ComplexState @fsm_cmdNextStageLimited(ptr @fsm0, %Nat32 2000)
	ret %fsm_ComplexState %12
13:
	br label %28
14:
	; else_1
; if_2
	%15 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%16 = load %fsm_StageId, ptr %15
	%17 = icmp eq %fsm_StageId %16, 2
	br %Bool %17, label %18, label %19
18:
	; then_2
	br label %27
19:
	; else_2
; if_3
	%20 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%21 = load %fsm_StageId, ptr %20
	%22 = icmp eq %fsm_StageId %21, 3
	br %Bool %22, label %23, label %26
23:
	; then_3
	%24 = call %fsm_ComplexState @fsm_cmdSwitchState(ptr @fsm0, ptr @state1)
	ret %fsm_ComplexState %24
25:
	br label %26
26:
	; endif_3
	br label %27
27:
	; endif_2
	br label %28
28:
	; endif_1
	br label %29
29:
	; endif_0
	%30 = load %fsm_ComplexState, ptr %state
	ret %fsm_ComplexState %30
}

define internal %fsm_ComplexState @routine1(%fsm_ComplexState %__state, ptr %payload) {
	%state = alloca %fsm_ComplexState
	store %fsm_ComplexState %__state, ptr %state
; if_0
	%1 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%2 = load %fsm_StageId, ptr %1
	%3 = icmp eq %fsm_StageId %2, 0
	br %Bool %3, label %4, label %7
4:
	; then_0
	%5 = call %fsm_ComplexState @fsm_cmdNextStage(ptr @fsm0)
	ret %fsm_ComplexState %5
6:
	br label %29
7:
	; else_0
; if_1
	%8 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%9 = load %fsm_StageId, ptr %8
	%10 = icmp eq %fsm_StageId %9, 1
	br %Bool %10, label %11, label %14
11:
	; then_1
	%12 = call %fsm_ComplexState @fsm_cmdNextStageLimited(ptr @fsm0, %Nat32 2000)
	ret %fsm_ComplexState %12
13:
	br label %28
14:
	; else_1
; if_2
	%15 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%16 = load %fsm_StageId, ptr %15
	%17 = icmp eq %fsm_StageId %16, 2
	br %Bool %17, label %18, label %19
18:
	; then_2
	br label %27
19:
	; else_2
; if_3
	%20 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%21 = load %fsm_StageId, ptr %20
	%22 = icmp eq %fsm_StageId %21, 3
	br %Bool %22, label %23, label %26
23:
	; then_3
	%24 = call %fsm_ComplexState @fsm_cmdSwitchState(ptr @fsm0, ptr @state2)
	ret %fsm_ComplexState %24
25:
	br label %26
26:
	; endif_3
	br label %27
27:
	; endif_2
	br label %28
28:
	; endif_1
	br label %29
29:
	; endif_0
	%30 = load %fsm_ComplexState, ptr %state
	ret %fsm_ComplexState %30
}

define internal %fsm_ComplexState @routine2(%fsm_ComplexState %__state, ptr %payload) {
	%state = alloca %fsm_ComplexState
	store %fsm_ComplexState %__state, ptr %state
; if_0
	%1 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%2 = load %fsm_StageId, ptr %1
	%3 = icmp eq %fsm_StageId %2, 0
	br %Bool %3, label %4, label %7
4:
	; then_0
	%5 = call %fsm_ComplexState @fsm_cmdNextStage(ptr @fsm0)
	ret %fsm_ComplexState %5
6:
	br label %29
7:
	; else_0
; if_1
	%8 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%9 = load %fsm_StageId, ptr %8
	%10 = icmp eq %fsm_StageId %9, 1
	br %Bool %10, label %11, label %14
11:
	; then_1
	%12 = call %fsm_ComplexState @fsm_cmdNextStageLimited(ptr @fsm0, %Nat32 2000)
	ret %fsm_ComplexState %12
13:
	br label %28
14:
	; else_1
; if_2
	%15 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%16 = load %fsm_StageId, ptr %15
	%17 = icmp eq %fsm_StageId %16, 2
	br %Bool %17, label %18, label %19
18:
	; then_2
	br label %27
19:
	; else_2
; if_3
	%20 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%21 = load %fsm_StageId, ptr %20
	%22 = icmp eq %fsm_StageId %21, 3
	br %Bool %22, label %23, label %26
23:
	; then_3
	%24 = call %fsm_ComplexState @fsm_cmdSwitchState(ptr @fsm0, ptr @state0)
	ret %fsm_ComplexState %24
25:
	br label %26
26:
	; endif_3
	br label %27
27:
	; endif_2
	br label %28
28:
	; endif_1
	br label %29
29:
	; endif_0
	%30 = load %fsm_ComplexState, ptr %state
	ret %fsm_ComplexState %30
}

@timecnt = internal global %Nat32 0
define %Int @main() {
	call void @fsm_init(ptr @fsm0, ptr @.str4, ptr @state0, ptr null)
; while_1
	br label %1
1:
	; again_1
	br %Bool 1, label %2, label %10
2:
	; body_1
; if_0
	%3 = load %Nat32, ptr @timecnt
	%4 = icmp ugt %Nat32 %3, 55555
	br %Bool %4, label %5, label %6
5:
	; then_0
	store %Nat32 0, ptr @timecnt
	call void @fsm_tick(ptr @fsm0)
	br label %9
6:
	; else_0
	%7 = load %Nat32, ptr @timecnt
	%8 = add %Nat32 %7, 1
	store %Nat32 %8, ptr @timecnt
	br label %9
9:
	; endif_0
	call void @fsm_task(ptr @fsm0)
	br label %1
10:
	; break_1
	ret %Int 0
}
