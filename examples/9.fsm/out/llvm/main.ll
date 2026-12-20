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
declare void @assert(%Bool zeroext %cond)

; from import "fsm"
%fsm_StageId = type %Word16
%fsm_ComplexState = type {
	ptr,
	%fsm_StageId
}

%fsm_ComplexState.regs = type [2 x %Nat64]
%fsm_StateServiceRoutine = type %fsm_ComplexState.regs (%fsm_ComplexState.regs, ptr)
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
declare %fsm_ComplexState.regs @fsm_cmdSwitchState(ptr %self, ptr %state)
declare %fsm_ComplexState.regs @fsm_cmdSwitchStage(ptr %self, %Word16 zeroext %stage)
declare %fsm_ComplexState.regs @fsm_cmdNextStage(ptr %self)
declare %fsm_ComplexState.regs @fsm_cmdNextStageLimited(ptr %self, %Nat32 %t)
declare %fsm_ComplexState.regs @fsm_getComplexState(ptr %__fsm)
declare ptr @fsm_getState(ptr %__fsm)
declare zeroext %fsm_StageId @fsm_getStage(ptr %__fsm)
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
define internal %fsm_ComplexState.regs @routine0(%fsm_ComplexState.regs %__state, ptr %payload) {
	%.tmp1 = alloca %fsm_ComplexState.regs
	%.tmp2 = alloca %fsm_ComplexState.regs
	%.tmp3 = alloca %fsm_ComplexState.regs
	%.tmp4 = alloca %fsm_ComplexState.regs
	%.tmp5 = alloca %fsm_ComplexState.regs
	%.tmp6 = alloca %fsm_ComplexState.regs
	%.tmp7 = alloca %fsm_ComplexState.regs
	%state = alloca %fsm_ComplexState.regs
	store %fsm_ComplexState.regs %__state, ptr %state
; if_0
	%1 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%2 = load %fsm_StageId, ptr %1
	%3 = icmp eq %fsm_StageId %2, 0
	br %Bool %3, label %4, label %9
4:
	; then_0
	%5 = call %fsm_ComplexState.regs @fsm_cmdNextStage(ptr @fsm0)
	store %fsm_ComplexState.regs %5, ptr %.tmp1
	%6 = load %fsm_ComplexState, ptr %.tmp1
	store %fsm_ComplexState %6, ptr %.tmp2
	%7 = load %fsm_ComplexState.regs, ptr %.tmp2
	ret %fsm_ComplexState.regs %7
8:
	br label %35
9:
	; else_0
; if_1
	%10 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%11 = load %fsm_StageId, ptr %10
	%12 = icmp eq %fsm_StageId %11, 1
	br %Bool %12, label %13, label %18
13:
	; then_1
	%14 = call %fsm_ComplexState.regs @fsm_cmdNextStageLimited(ptr @fsm0, %Nat32 2000)
	store %fsm_ComplexState.regs %14, ptr %.tmp3
	%15 = load %fsm_ComplexState, ptr %.tmp3
	store %fsm_ComplexState %15, ptr %.tmp4
	%16 = load %fsm_ComplexState.regs, ptr %.tmp4
	ret %fsm_ComplexState.regs %16
17:
	br label %34
18:
	; else_1
; if_2
	%19 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%20 = load %fsm_StageId, ptr %19
	%21 = icmp eq %fsm_StageId %20, 2
	br %Bool %21, label %22, label %23
22:
	; then_2
	br label %33
23:
	; else_2
; if_3
	%24 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%25 = load %fsm_StageId, ptr %24
	%26 = icmp eq %fsm_StageId %25, 3
	br %Bool %26, label %27, label %32
27:
	; then_3
	%28 = call %fsm_ComplexState.regs @fsm_cmdSwitchState(ptr @fsm0, ptr @state1)
	store %fsm_ComplexState.regs %28, ptr %.tmp5
	%29 = load %fsm_ComplexState, ptr %.tmp5
	store %fsm_ComplexState %29, ptr %.tmp6
	%30 = load %fsm_ComplexState.regs, ptr %.tmp6
	ret %fsm_ComplexState.regs %30
31:
	br label %32
32:
	; endif_3
	br label %33
33:
	; endif_2
	br label %34
34:
	; endif_1
	br label %35
35:
	; endif_0
	%36 = load %fsm_ComplexState, ptr %state
	store %fsm_ComplexState %36, ptr %.tmp7
	%37 = load %fsm_ComplexState.regs, ptr %.tmp7
	ret %fsm_ComplexState.regs %37
}

define internal %fsm_ComplexState.regs @routine1(%fsm_ComplexState.regs %__state, ptr %payload) {
	%.tmp1 = alloca %fsm_ComplexState.regs
	%.tmp2 = alloca %fsm_ComplexState.regs
	%.tmp3 = alloca %fsm_ComplexState.regs
	%.tmp4 = alloca %fsm_ComplexState.regs
	%.tmp5 = alloca %fsm_ComplexState.regs
	%.tmp6 = alloca %fsm_ComplexState.regs
	%.tmp7 = alloca %fsm_ComplexState.regs
	%state = alloca %fsm_ComplexState.regs
	store %fsm_ComplexState.regs %__state, ptr %state
; if_0
	%1 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%2 = load %fsm_StageId, ptr %1
	%3 = icmp eq %fsm_StageId %2, 0
	br %Bool %3, label %4, label %9
4:
	; then_0
	%5 = call %fsm_ComplexState.regs @fsm_cmdNextStage(ptr @fsm0)
	store %fsm_ComplexState.regs %5, ptr %.tmp1
	%6 = load %fsm_ComplexState, ptr %.tmp1
	store %fsm_ComplexState %6, ptr %.tmp2
	%7 = load %fsm_ComplexState.regs, ptr %.tmp2
	ret %fsm_ComplexState.regs %7
8:
	br label %35
9:
	; else_0
; if_1
	%10 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%11 = load %fsm_StageId, ptr %10
	%12 = icmp eq %fsm_StageId %11, 1
	br %Bool %12, label %13, label %18
13:
	; then_1
	%14 = call %fsm_ComplexState.regs @fsm_cmdNextStageLimited(ptr @fsm0, %Nat32 2000)
	store %fsm_ComplexState.regs %14, ptr %.tmp3
	%15 = load %fsm_ComplexState, ptr %.tmp3
	store %fsm_ComplexState %15, ptr %.tmp4
	%16 = load %fsm_ComplexState.regs, ptr %.tmp4
	ret %fsm_ComplexState.regs %16
17:
	br label %34
18:
	; else_1
; if_2
	%19 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%20 = load %fsm_StageId, ptr %19
	%21 = icmp eq %fsm_StageId %20, 2
	br %Bool %21, label %22, label %23
22:
	; then_2
	br label %33
23:
	; else_2
; if_3
	%24 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%25 = load %fsm_StageId, ptr %24
	%26 = icmp eq %fsm_StageId %25, 3
	br %Bool %26, label %27, label %32
27:
	; then_3
	%28 = call %fsm_ComplexState.regs @fsm_cmdSwitchState(ptr @fsm0, ptr @state2)
	store %fsm_ComplexState.regs %28, ptr %.tmp5
	%29 = load %fsm_ComplexState, ptr %.tmp5
	store %fsm_ComplexState %29, ptr %.tmp6
	%30 = load %fsm_ComplexState.regs, ptr %.tmp6
	ret %fsm_ComplexState.regs %30
31:
	br label %32
32:
	; endif_3
	br label %33
33:
	; endif_2
	br label %34
34:
	; endif_1
	br label %35
35:
	; endif_0
	%36 = load %fsm_ComplexState, ptr %state
	store %fsm_ComplexState %36, ptr %.tmp7
	%37 = load %fsm_ComplexState.regs, ptr %.tmp7
	ret %fsm_ComplexState.regs %37
}

define internal %fsm_ComplexState.regs @routine2(%fsm_ComplexState.regs %__state, ptr %payload) {
	%.tmp1 = alloca %fsm_ComplexState.regs
	%.tmp2 = alloca %fsm_ComplexState.regs
	%.tmp3 = alloca %fsm_ComplexState.regs
	%.tmp4 = alloca %fsm_ComplexState.regs
	%.tmp5 = alloca %fsm_ComplexState.regs
	%.tmp6 = alloca %fsm_ComplexState.regs
	%.tmp7 = alloca %fsm_ComplexState.regs
	%state = alloca %fsm_ComplexState.regs
	store %fsm_ComplexState.regs %__state, ptr %state
; if_0
	%1 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%2 = load %fsm_StageId, ptr %1
	%3 = icmp eq %fsm_StageId %2, 0
	br %Bool %3, label %4, label %9
4:
	; then_0
	%5 = call %fsm_ComplexState.regs @fsm_cmdNextStage(ptr @fsm0)
	store %fsm_ComplexState.regs %5, ptr %.tmp1
	%6 = load %fsm_ComplexState, ptr %.tmp1
	store %fsm_ComplexState %6, ptr %.tmp2
	%7 = load %fsm_ComplexState.regs, ptr %.tmp2
	ret %fsm_ComplexState.regs %7
8:
	br label %35
9:
	; else_0
; if_1
	%10 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%11 = load %fsm_StageId, ptr %10
	%12 = icmp eq %fsm_StageId %11, 1
	br %Bool %12, label %13, label %18
13:
	; then_1
	%14 = call %fsm_ComplexState.regs @fsm_cmdNextStageLimited(ptr @fsm0, %Nat32 2000)
	store %fsm_ComplexState.regs %14, ptr %.tmp3
	%15 = load %fsm_ComplexState, ptr %.tmp3
	store %fsm_ComplexState %15, ptr %.tmp4
	%16 = load %fsm_ComplexState.regs, ptr %.tmp4
	ret %fsm_ComplexState.regs %16
17:
	br label %34
18:
	; else_1
; if_2
	%19 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%20 = load %fsm_StageId, ptr %19
	%21 = icmp eq %fsm_StageId %20, 2
	br %Bool %21, label %22, label %23
22:
	; then_2
	br label %33
23:
	; else_2
; if_3
	%24 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%25 = load %fsm_StageId, ptr %24
	%26 = icmp eq %fsm_StageId %25, 3
	br %Bool %26, label %27, label %32
27:
	; then_3
	%28 = call %fsm_ComplexState.regs @fsm_cmdSwitchState(ptr @fsm0, ptr @state0)
	store %fsm_ComplexState.regs %28, ptr %.tmp5
	%29 = load %fsm_ComplexState, ptr %.tmp5
	store %fsm_ComplexState %29, ptr %.tmp6
	%30 = load %fsm_ComplexState.regs, ptr %.tmp6
	ret %fsm_ComplexState.regs %30
31:
	br label %32
32:
	; endif_3
	br label %33
33:
	; endif_2
	br label %34
34:
	; endif_1
	br label %35
35:
	; endif_0
	%36 = load %fsm_ComplexState, ptr %state
	store %fsm_ComplexState %36, ptr %.tmp7
	%37 = load %fsm_ComplexState.regs, ptr %.tmp7
	ret %fsm_ComplexState.regs %37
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
