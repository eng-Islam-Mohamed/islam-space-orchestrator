class Check {
    static void right(boolean value) { if (!value) throw new AssertionError(); }

    public static void main(String[] arguments) {
        Bank bank = new Bank();
        bank.deposit(100);
        bank.withdraw(30);
        right(bank.getBalance() == 70);
        bank.withdraw(500);
        right(bank.getBalance() == 70);
        bank.deposit(-5);
        right(bank.getBalance() == 70);
        right(bank.sameOwner(new String("a"), "a"));
        right(bank.averageMove() == 35.0);
        bank.removeMove(-30);
        right(bank.averageMove() == 100.0);
        right(new Bank().averageMove() == 0);
        System.out.println("RIGHT");
    }
}
